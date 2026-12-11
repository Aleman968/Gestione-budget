"""Abbonamenti ricorrenti per Betting Manager.

Le scadenze maturate vengono contabilizzate quando l'app viene aperta.
La configurazione usa righe isolate della tabella config esistente:
non richiede migrazioni e non altera le spese gia' presenti.
"""
import calendar
import json
import math
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pandas as pd

PERIOD_MONTHS = {"Mensile": 1, "Trimestrale": 3, "Semestrale": 6, "Annuale": 12}
CONFIG_PREFIX = "bm_rec_v1_"
AUTO_RE = re.compile(r"^\[BMREC\|(\d+)\|(\d{4}-\d{2}-\d{2})\](?:\s+|$)")


def today_in_italy():
    try:
        return datetime.now(ZoneInfo("Europe/Rome")).date()
    except Exception:
        return date.today()


def _clean(value):
    return " ".join(str(value or "").strip().casefold().split())


def _group_key(row):
    return (
        _clean(row.get("servizio")),
        _clean(row.get("categoria")),
        str(row.get("periodicita", "")).strip(),
    )


def add_anchor_months(anchor, months):
    """Il 31 gennaio -> 28 febbraio -> 31 marzo, senza deriva del giorno."""
    index = anchor.year * 12 + anchor.month - 1 + months
    year, m0 = divmod(index, 12)
    month = m0 + 1
    day = min(anchor.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _cost_date(value):
    parsed = pd.to_datetime(value, errors="coerce")
    return None if pd.isna(parsed) else parsed.date()


def _auto_marker(row):
    return AUTO_RE.match(str(row.get("note", "") or ""))


def _normalize_ids(value):
    return sorted({int(i) for i in value if str(i).strip().isdigit()})


def _load_subscriptions(config_rows):
    result = {}
    for cfg in config_rows:
        key = str(cfg.get("chiave", ""))
        if not key.startswith(CONFIG_PREFIX):
            continue
        try:
            item = json.loads(cfg.get("valore", "{}"))
            sid = int(item["id"])
            if key != f"{CONFIG_PREFIX}{sid}":
                raise ValueError("ID non coerente")
            if item["periodicita"] not in PERIOD_MONTHS:
                raise ValueError("Periodicita' sconosciuta")
            date.fromisoformat(item["anchor_date"])
            if item.get("resume_from"):
                date.fromisoformat(item["resume_from"])
            amount = float(item["importo"])
            if not math.isfinite(amount) or amount < 0:
                raise ValueError("Importo non valido")
            item["importo"] = amount
            item["source_ids"] = _normalize_ids(item.get("source_ids", []))
            item["active"] = bool(item.get("active", True))
            item["config_row_id"] = int(cfg["id"])
            result[sid] = item
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            raise ValueError(f"Configurazione abbonamento non valida ({key}): {exc}") from exc
    return result


def _belongs_to_subscription(row, sub):
    tag = _auto_marker(row)
    if tag:
        return int(tag.group(1)) == int(sub["id"])
    if int(row.get("id", -1)) in sub["source_ids"]:
        return True
    return (
        str(row.get("periodicita", "")) == sub["periodicita"]
        and _group_key(row) == _group_key(sub)
    )


def _update_config_record(sub, select_config, update):
    rows = select_config("config")
    key = f"{CONFIG_PREFIX}{int(sub['id'])}"
    found = next((r for r in rows if str(r.get("chiave")) == key), None)
    if not found:
        raise ValueError(f"Abbonamento {sub['id']} non trovato in config")
    to_save = {k: v for k, v in sub.items() if k != "config_row_id"}
    update("config", int(found["id"]), {
        "chiave": key,
        "valore": json.dumps(to_save, ensure_ascii=False, sort_keys=True),
    })


def sync_recurring_costs(costs, select, insert, update, normalize_costs, today=None):
    """Registra solo scadenze >= ultima spesa manuale e <= oggi.

    Le spese manuali gia' presenti nello stesso mese di una scadenza
    impediscono di creare un secondo addebito. Le note BMREC identificano
    i rinnovi automatici. Nessun aggiornamento massivo delle tabelle.
    """
    today = today or today_in_italy()
    cfg_rows = select("config")  # Se non accessibile, non scrive nessuna spesa.
    subscriptions = _load_subscriptions(cfg_rows)
    items = costs.to_dict("records")

    # Converte le voci storiche ricorrenti in un solo abbonamento per servizio.
    # La ricorrenza si attiva oggi: non inventa addebiti storici prima dell'attivazione.
    manual = [
        r for r in items
        if not _auto_marker(r)
        and str(r.get("periodicita", "")) in PERIOD_MONTHS
        and _clean(r.get("servizio"))
        and _cost_date(r.get("data")) is not None
    ]
    groups = {}
    for row in manual:
        groups.setdefault(_group_key(row), []).append(row)
    for group in groups.values():
        group.sort(key=lambda r: (_cost_date(r["data"]), int(r["id"])))
        ids = sorted({int(r["id"]) for r in group})
        matching = next(
            (sub for sub in subscriptions.values()
             if set(sub["source_ids"]) & set(ids)),
            None,
        )
        if matching is None:
            matching = next(
                (sub for sub in subscriptions.values()
                 if _group_key(sub) == _group_key(group[-1])),
                None,
            )
        if matching is not None:
            combined = sorted(set(matching["source_ids"]) | set(ids))
            if combined != matching["source_ids"]:
                matching["source_ids"] = combined
                _update_config_record(matching, select, update)
            continue

        latest = group[-1]
        sub_id = min(ids)
        if sub_id in subscriptions:
            raise ValueError("Conflitto tra identificativi degli abbonamenti")
        sub = {
            "id": sub_id,
            "servizio": str(latest["servizio"]).strip(),
            "categoria": str(latest["categoria"]).strip(),
            "periodicita": str(latest["periodicita"]).strip(),
            "importo": float(latest["importo"]),
            "anchor_date": _cost_date(latest["data"]).isoformat(),
            "active": True,
            "resume_from": today.isoformat(),  # Non generare arretrati anteriori alla prima attivazione.
            "source_ids": ids,
        }
        if not math.isfinite(sub["importo"]) or sub["importo"] < 0:
            raise ValueError(f"Importo non valido per {sub['servizio']}")
        insert("config", {
            "chiave": f"{CONFIG_PREFIX}{sub_id}",
            "valore": json.dumps(sub, ensure_ascii=False, sort_keys=True),
        })
        subscriptions[sub_id] = sub

    created = 0
    for sub in sorted(subscriptions.values(), key=lambda s: s["id"]):
        if not sub.get("active", True):
            continue
        anchor = date.fromisoformat(sub["anchor_date"])
        resume_from = (
            date.fromisoformat(sub["resume_from"]) if sub.get("resume_from") else anchor
        )
        interval = PERIOD_MONTHS[sub["periodicita"]]
        covered = set()
        for row in items:
            if _belongs_to_subscription(row, sub):
                d = _cost_date(row.get("data"))
                if d is not None:
                    covered.add((d.year, d.month))
        for occurrence in range(1, 1201):
            due = add_anchor_months(anchor, occurrence * interval)
            if due > today:
                break
            if due < resume_from or (due.year, due.month) in covered:
                continue
            # Rilettura prima di scrivere: tutela da riaperture o aggiornamenti
            # dell'archivio avvenuti dopo il caricamento iniziale.
            current_rows = select("spese")
            if any(_belongs_to_subscription(r, sub) and
                   (lambda d: d is not None and (d.year, d.month) == (due.year, due.month))(
                       _cost_date(r.get("data"))) for r in current_rows):
                covered.add((due.year, due.month))
                continue
            payload = {
                "data": due.isoformat(),
                "servizio": sub["servizio"],
                "categoria": sub["categoria"],
                "importo": float(sub["importo"]),
                "periodicita": sub["periodicita"],
                "note": f"[BMREC|{sub['id']}|{due.isoformat()}] Rinnovo automatico",
            }
            inserted = insert("spese", payload)
            if not inserted:
                raise RuntimeError(f"Il rinnovo del {due.isoformat()} non risulta salvato")
            items.extend(inserted)
            created += 1
            covered.add((due.year, due.month))
        else:
            raise ValueError(f"Troppe scadenze per {sub['servizio']}; verifica l'archivio")
    return sorted(subscriptions.values(), key=lambda s: s["servizio"].casefold()), created


def save_subscription(sub, amount, active, select, update, today=None):
    """Modifiche valide per i prossimi rinnovi; lo storico resta immutato."""
    amount = float(amount)
    if not math.isfinite(amount) or amount < 0:
        raise ValueError("L'importo dell'abbonamento deve essere positivo o nullo")
    updated = dict(sub)
    was_active = bool(updated.get("active", True))
    updated["importo"] = amount
    updated["active"] = bool(active)
    if not was_active and active:
        updated["resume_from"] = (today or today_in_italy()).isoformat()
    _update_config_record(updated, select, update)
    return updated
