import streamlit as st
import pandas as pd
import json
import re
import hmac
import zipfile
import requests
from pathlib import Path
from datetime import date
from io import BytesIO
from betting_recurring import sync_recurring_costs, save_subscription

st.set_page_config(page_title='Betting Manager', page_icon='📊', layout='wide')

st.markdown('''
<style>
.stApp{background:#f7f9fc;color:#0f172a}
.block-container{max-width:1450px;padding-top:1rem;padding-bottom:2rem}
.kpi-card{background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:16px 17px;box-shadow:0 4px 14px rgba(15,23,42,.04);height:100%}
.kpi-label{font-size:.70rem;font-weight:900;color:#64748b;letter-spacing:.05em;text-transform:uppercase}
.kpi-value{font-size:1.65rem;font-weight:950;color:#0f172a;margin-top:7px}
.kpi-sub{font-size:.75rem;color:#64748b;margin-top:5px}
.kpi-pos{color:#16a34a!important}.kpi-neg{color:#dc2626!important}
.section-card{background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:18px;box-shadow:0 4px 14px rgba(15,23,42,.04);margin-bottom:14px}
.month-card{background:#fff;border:1px solid #e2e8f0;border-radius:13px;padding:12px 10px;text-align:center;min-height:112px}
.month-name{font-weight:950;color:#102a56;font-size:.75rem}
.month-profit{font-weight:950;font-size:1rem;margin-top:7px}
.month-meta{font-size:.69rem;color:#64748b;margin-top:4px}
div[data-testid="stDataFrame"]{border:1px solid #e2e8f0;border-radius:12px;overflow:hidden}

/* ===== PROFESSIONAL UI V1.7 ===== */
header[data-testid="stHeader"]{
    background:rgba(247,249,252,.88);
    backdrop-filter:blur(10px);
}
section[data-testid="stSidebar"]{
    background:#121e35!important;
    border-right:1px solid #243955;
}
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] span {color:#d9e3f2!important}
section[data-testid="stSidebar"] [role="radiogroup"] label:hover {background:#283955!important}
section[data-testid="stSidebar"] > div{
    padding-top:1rem;
}
section[data-testid="stSidebar"] [role="radiogroup"] label{
    border-radius:10px;
    padding:7px 9px;
    margin:2px 0;
}
section[data-testid="stSidebar"] [role="radiogroup"] label:hover{
    background:#f3f6fb;
}
.block-container{
    max-width:1500px;
    padding-top:1.35rem;
}
h1{
    font-size:2rem!important;
    font-weight:900!important;
    letter-spacing:-.035em!important;
    margin-bottom:.15rem!important;
}
h2,h3{
    letter-spacing:-.02em!important;
}
div[data-testid="stMetric"]{
    background:#ffffff;
    border:1px solid #e4eaf1;
    border-radius:16px;
    padding:14px 15px;
    box-shadow:0 5px 18px rgba(15,23,42,.045);
}
div[data-testid="stMetricLabel"]{
    color:#64748b;
    font-weight:800;
}
div[data-testid="stMetricValue"]{
    color:#102a56;
    font-weight:900;
}
.kpi-card{
    border-radius:17px!important;
    border:1px solid #e4eaf1!important;
    box-shadow:0 6px 20px rgba(15,23,42,.045)!important;
    transition:transform .12s ease, box-shadow .12s ease;
}
.kpi-card:hover{
    transform:translateY(-1px);
    box-shadow:0 8px 24px rgba(15,23,42,.07)!important;
}
.kpi-label{
    font-size:.66rem!important;
    letter-spacing:.075em!important;
}
.kpi-value{
    letter-spacing:-.035em;
}
.section-card{
    border-radius:18px!important;
    border:1px solid #e4eaf1!important;
    box-shadow:0 6px 20px rgba(15,23,42,.045)!important;
}
.month-card{
    border-radius:15px!important;
    border:1px solid #e4eaf1!important;
    box-shadow:0 4px 13px rgba(15,23,42,.035);
    transition:transform .12s ease, border-color .12s ease;
}
.month-card:hover{
    transform:translateY(-2px);
    border-color:#cbd8e8!important;
}
.month-name{
    letter-spacing:.08em;
}
div[data-testid="stDataFrame"]{
    background:#fff;
    border:1px solid #e4eaf1!important;
    border-radius:15px!important;
    box-shadow:0 4px 14px rgba(15,23,42,.035);
}
div[data-testid="stButton"] > button,
div[data-testid="stDownloadButton"] > button,
button[kind="primary"]{
    border-radius:11px!important;
    min-height:42px;
    font-weight:800!important;
}
div[data-testid="stTextInput"] input,
div[data-testid="stNumberInput"] input,
div[data-baseweb="select"] > div{
    border-radius:10px!important;
}
div[data-testid="stExpander"]{
    background:#fff;
    border:1px solid #e4eaf1!important;
    border-radius:14px!important;
}
div[data-testid="stTabs"] button{
    font-weight:800;
}
[data-testid="stVerticalBlockBorderWrapper"]{
    border-radius:16px!important;
}
hr{
    border-color:#e8edf3!important;
}
.app-eyebrow{
    color:#2563eb;
    font-size:.68rem;
    font-weight:900;
    letter-spacing:.12em;
    text-transform:uppercase;
    margin-bottom:2px;
}
.app-header{
    background:linear-gradient(135deg,#ffffff 0%,#f4f8ff 100%);
    border:1px solid #e1e8f0;
    border-radius:18px;
    padding:18px 20px;
    margin-bottom:16px;
    box-shadow:0 5px 18px rgba(15,23,42,.04);
}
.app-header-title{
    color:#0f172a;
    font-size:1.65rem;
    font-weight:950;
    letter-spacing:-.035em;
}
.app-header-sub{
    color:#64748b;
    font-size:.82rem;
    margin-top:4px;
}

</style>
''', unsafe_allow_html=True)

BET_COLUMNS = ['id','data','descrizione','tipo','quota','stake','esito','ritorno','profitto','note','evento_1','quota_1','evento_2','quota_2']
COST_COLUMNS = ['id','data','servizio','categoria','importo','periodicita','note']

# Metadati delle nuove giocate: salvati nella colonna note già esistente.
# Nessuna modifica alle tabelle Supabase e nessuna conversione dello storico.
STRATEGIES = ['PRE-MATCH', 'LIVE', 'ALTRO', 'Non classificata']
LEG_RESULTS = ['Non registrato', 'Vinta', 'Persa', 'Void']
BET_META_PATTERN = re.compile(r'^\[BM2\|([^|\]]+)\|([^|\]]+)\|([^|\]]+)\](?:\s+|$)')


def split_bet_note(value):
    raw = '' if value is None or pd.isna(value) else str(value)
    match = BET_META_PATTERN.match(raw)
    if not match:
        return 'Non classificata', 'Non registrato', 'Non registrato', raw
    strategy, first, second = match.group(1), match.group(2), match.group(3)
    if strategy not in STRATEGIES or first not in LEG_RESULTS or second not in LEG_RESULTS:
        return 'Non classificata', 'Non registrato', 'Non registrato', raw
    return strategy, first, second, raw[match.end():].strip()


def pack_bet_note(note, strategy, first='Non registrato', second='Non registrato'):
    strategy = strategy if strategy in STRATEGIES else 'Non classificata'
    first = first if first in LEG_RESULTS else 'Non registrato'
    second = second if second in LEG_RESULTS else 'Non registrato'
    body = str(note or '').strip()
    if strategy == 'Non classificata' and first == second == 'Non registrato':
        return body
    return f'[BM2|{strategy}|{first}|{second}] {body}'.strip()


def enrich_bets(bets):
    """Colonne di lettura soltanto: non modifica il database."""
    view = bets.copy()
    if view.empty:
        for col in ['strategia', 'esito_1', 'esito_2', 'note_leggibili']:
            view[col] = pd.Series(dtype=str)
        return view
    unpacked = [split_bet_note(n) for n in view['note']]
    view['strategia'] = [x[0] for x in unpacked]
    view['esito_1'] = [x[1] for x in unpacked]
    view['esito_2'] = [x[2] for x in unpacked]
    view['note_leggibili'] = [x[3] for x in unpacked]
    return view


# ============================================================
# SUPABASE CLOUD
# ============================================================
def _supabase_cfg():
    try:
        cfg = st.secrets['supabase']
        url = str(cfg['url']).rstrip('/')
        key = str(cfg['key']).strip()
        if not url or not key:
            raise ValueError
        return url, key
    except Exception:
        st.error('Configurazione Supabase mancante o non valida. Controlla .streamlit/secrets.toml.')
        st.stop()

def _sb_headers(prefer=None):
    _, key = _supabase_cfg()
    h = {
        'apikey': key,
        'Authorization': f'Bearer {key}',
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }
    if prefer:
        h['Prefer'] = prefer
    return h

_TABLE_CACHE = {}

def _resolve_table(logical):
    if logical in _TABLE_CACHE:
        return _TABLE_CACHE[logical]
    candidates = {
        'giocate': ['giocate', 'Giocate'],
        'spese': ['spese', 'Spese'],
        'config': ['config', 'Config']
    }[logical]
    base, _ = _supabase_cfg()
    for name in candidates:
        try:
            r = requests.get(
                f'{base}/rest/v1/{name}',
                headers=_sb_headers(),
                params={'select':'id','limit':'1'},
                timeout=15
            )
            if r.status_code < 400:
                _TABLE_CACHE[logical] = name
                return name
        except Exception:
            pass
    st.error(f"Tabella Supabase non trovata: {logical}. Verifica nome tabella e policy RLS.")
    st.stop()

def _sb_select(logical):
    base, _ = _supabase_cfg()
    table = _resolve_table(logical)
    r = requests.get(
        f'{base}/rest/v1/{table}',
        headers=_sb_headers(),
        params={'select':'*','order':'id.asc'},
        timeout=20
    )
    if r.status_code >= 400:
        raise RuntimeError(f'SELECT {table}: {r.status_code} {r.text}')
    return r.json()

def _sb_insert(logical, payload):
    base, _ = _supabase_cfg()
    table = _resolve_table(logical)
    r = requests.post(
        f'{base}/rest/v1/{table}',
        headers=_sb_headers('return=representation'),
        json=payload,
        timeout=20
    )
    if r.status_code >= 400:
        raise RuntimeError(f'INSERT {table}: {r.status_code} {r.text}')
    rows = r.json() if r.text else []
    if not rows:
        raise RuntimeError(f'INSERT {table}: nessuna riga creata.')
    return rows

def _sb_update(logical, row_id, payload):
    base, _ = _supabase_cfg()
    table = _resolve_table(logical)
    r = requests.patch(
        f'{base}/rest/v1/{table}',
        headers=_sb_headers('return=representation'),
        params={'id': f'eq.{int(row_id)}'},
        json=payload,
        timeout=20
    )
    if r.status_code >= 400:
        raise RuntimeError(f'UPDATE {table}: {r.status_code} {r.text}')
    updated = r.json() if r.text else []
    if not updated:
        raise RuntimeError(f'UPDATE {table}: nessuna riga aggiornata (ID {row_id}).')

def _sb_delete(logical, row_id):
    base, _ = _supabase_cfg()
    table = _resolve_table(logical)
    r = requests.delete(
        f'{base}/rest/v1/{table}',
        headers=_sb_headers('return=representation'),
        params={'id': f'eq.{int(row_id)}'},
        timeout=20
    )
    if r.status_code >= 400:
        raise RuntimeError(f'DELETE {table}: {r.status_code} {r.text}')
    deleted = r.json() if r.text else []
    if not deleted:
        raise RuntimeError(f'DELETE {table}: nessuna riga eliminata (ID {row_id}).')

def normalize_bets(df):
    df = df.copy()
    for c in BET_COLUMNS:
        if c not in df.columns:
            df[c] = ''
    df['data'] = pd.to_datetime(df['data'], errors='coerce')
    for c in ['quota','stake','ritorno','profitto','quota_1','quota_2']:
        df[c] = pd.to_numeric(df[c], errors='coerce').fillna(0.0)
    df['id'] = pd.to_numeric(df['id'], errors='coerce').fillna(0).astype(int)
    for column in ['descrizione','tipo','esito','note','evento_1','evento_2']:
        df[column] = df[column].fillna('').astype(str)
    return df[BET_COLUMNS]

def normalize_costs(df):
    df = df.copy()
    for c in COST_COLUMNS:
        if c not in df.columns:
            df[c] = ''
    df['data'] = pd.to_datetime(df['data'], errors='coerce')
    df['importo'] = pd.to_numeric(df['importo'], errors='coerce').fillna(0.0)
    df['id'] = pd.to_numeric(df['id'], errors='coerce').fillna(0).astype(int)
    for column in ['servizio','categoria','periodicita','note']:
        df[column] = df[column].fillna('').astype(str)
    return df[COST_COLUMNS]

def load_bets():
    rows = _sb_select('giocate')
    return normalize_bets(pd.DataFrame(rows) if rows else pd.DataFrame(columns=BET_COLUMNS))

def load_costs():
    rows = _sb_select('spese')
    return normalize_costs(pd.DataFrame(rows) if rows else pd.DataFrame(columns=COST_COLUMNS))

def _iso_date(v):
    d = pd.to_datetime(v, errors='coerce')
    return None if pd.isna(d) else d.date().isoformat()

def _bet_payload(row):
    return {
        'data': _iso_date(row.get('data')),
        'descrizione': str(row.get('descrizione','') or ''),
        'tipo': str(row.get('tipo','') or ''),
        'quota': float(row.get('quota',0) or 0),
        'stake': float(row.get('stake',0) or 0),
        'esito': str(row.get('esito','') or ''),
        'ritorno': float(row.get('ritorno',0) or 0),
        'profitto': float(row.get('profitto',0) or 0),
        'note': str(row.get('note','') or ''),
        'evento_1': str(row.get('evento_1','') or ''),
        'quota_1': float(row.get('quota_1',0) or 0),
        'evento_2': str(row.get('evento_2','') or ''),
        'quota_2': float(row.get('quota_2',0) or 0)
    }

def _cost_payload(row):
    return {
        'data': _iso_date(row.get('data')),
        'servizio': str(row.get('servizio','') or ''),
        'categoria': str(row.get('categoria','') or ''),
        'importo': float(row.get('importo',0) or 0),
        'periodicita': str(row.get('periodicita','') or ''),
        'note': str(row.get('note','') or '')
    }

# IMPORTANTE: non usare sincronizzazioni dell'intero archivio.
# Ogni azione aggiorna esclusivamente la riga coinvolta tramite _sb_insert,
# _sb_update o _sb_delete. Le operazioni massivamente distruttive sono disabilitate.

def load_config():
    """Una configurazione non leggibile non deve passare inosservata."""
    out = {'capitale_iniziale': 1000.0}
    try:
        rows = _sb_select('config')
        for row in rows:
            if str(row.get('chiave', '')) == 'capitale_iniziale':
                out['capitale_iniziale'] = float(row.get('valore', 1000.0))
                break
        else:
            st.session_state['bm_config_warning'] = (
                "La tabella config è raggiungibile, ma non contiene il valore "
                "'capitale_iniziale'. Il capitale visualizzato è provvisorio (€ 1.000)."
            )
    except Exception as exc:
        st.session_state['bm_config_warning'] = (
            "Non è stato possibile leggere il capitale dalla tabella config: "
            f"{type(exc).__name__}: {exc}. È mostrato il valore predefinito (€ 1.000)."
        )
    return out

def save_config(cfg):
    rows = _sb_select('config')
    found = next((r for r in rows if str(r.get('chiave','')) == 'capitale_iniziale'), None)
    payload = {'chiave':'capitale_iniziale','valore':str(float(cfg['capitale_iniziale']))}
    if found:
        _sb_update('config', found['id'], payload)
    else:
        _sb_insert('config', payload)

def next_id(df):
    return int(df['id'].max()) + 1 if len(df) else 1


def fmt_eur(x):
    return f"€ {float(x):,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')


def fmt_pct(x):
    return f'{float(x)*100:.1f}%'


def metrics_for(bets, costs, capital):
    """I costi software sono esterni al bankroll; cashout incluso nelle chiuse."""
    settled = bets[bets['esito'].isin(['Vinta', 'Persa', 'Cashout', 'Void'])].copy()
    opened = bets[bets['esito'] == 'Aperta'].copy()
    total_staked = float(settled['stake'].sum())
    total_return = float(settled['ritorno'].sum())
    betting_profit = float(settled['profitto'].sum())
    total_costs = float(costs['importo'].sum())
    net_profit = betting_profit - total_costs
    won = int((settled['esito'] == 'Vinta').sum())
    lost = int((settled['esito'] == 'Persa').sum())
    cashouts = int((settled['esito'] == 'Cashout').sum())
    hit = won / (won + lost) if (won + lost) else 0.0
    avg_odds = (float(settled.loc[settled['quota'] > 0, 'quota'].mean())
                if (settled['quota'] > 0).any() else 0.0)
    roi_bet = betting_profit / total_staked if total_staked else 0.0
    open_stake = float(opened['stake'].sum())
    betting_bankroll = float(capital) + betting_profit
    return {
        'total_staked': total_staked,
        'total_return': total_return,
        'betting_profit': betting_profit,
        'total_costs': total_costs,
        'net_profit': net_profit,
        'won': won, 'lost': lost, 'cashouts': cashouts,
        'hit': hit, 'avg_odds': avg_odds, 'roi_bet': roi_bet,
        'bankroll': betting_bankroll,
        'bankroll_available': betting_bankroll - open_stake,
        'open_stake': open_stake, 'open_count': len(opened),
        'n_bets': len(settled),
    }


def bankroll_snapshot(all_bets, capital, cutoff_date=None):
    """Saldo betting dall'inizio, NON solo dalle giocate dell'anno selezionato.

    Non sottrae abbonamenti. Il dato storico usa la data della giocata,
    poiche' l'archivio non contiene la data di chiusura effettiva.
    """
    scope = all_bets.copy()
    if cutoff_date is not None and not scope.empty:
        dates = pd.to_datetime(scope['data'], errors='coerce')
        scope = scope[dates <= pd.Timestamp(cutoff_date)]
    done = scope[scope['esito'].isin(['Vinta', 'Persa', 'Cashout', 'Void'])]
    pending = scope[scope['esito'] == 'Aperta']
    realized = float(done['profitto'].sum())
    locked = float(pending['stake'].sum())
    total = float(capital) + realized
    return {'total': total, 'available': total - locked,
            'locked': locked, 'pending': len(pending)}


def max_drawdown(bets, capital=0.0):
    """Drawdown del solo betting: NON comprende spese pagate esternamente."""
    events = []
    for _, row in bets[bets['esito'].isin(['Vinta', 'Persa', 'Cashout', 'Void'])].iterrows():
        if pd.notna(row['data']):
            events.append((row['data'], int(row['id']), float(row['profitto'])))
    events.sort(key=lambda x: (x[0], x[1]))
    balance = float(capital)
    peak = balance
    drawdown = 0.0
    for _, _, profit in events:
        balance += profit
        peak = max(peak, balance)
        drawdown = max(drawdown, peak - balance)
    return drawdown


def strategy_performance(bets):
    """Mostra rendimento per strategia; giocate precedenti restano Non classificate."""
    view = enrich_bets(bets)
    columns = ['Strategia', 'Giocate chiuse', 'Giocate aperte', 'Puntato €',
               'Utile betting €', 'ROI betting %', 'Hit rate %', 'Cashout']
    if view.empty:
        return pd.DataFrame(columns=columns)
    rows = []
    for strategy, part in view.groupby('strategia', sort=False):
        result = metrics_for(part, pd.DataFrame(columns=COST_COLUMNS), 0)
        rows.append({
            'Strategia': strategy,
            'Giocate chiuse': result['n_bets'],
            'Giocate aperte': result['open_count'],
            'Puntato €': round(result['total_staked'], 2),
            'Utile betting €': round(result['betting_profit'], 2),
            'ROI betting %': round(result['roi_bet'] * 100, 1),
            'Hit rate %': round(result['hit'] * 100, 1) if result['won'] + result['lost'] else None,
            'Cashout': result['cashouts'],
        })
    return pd.DataFrame(rows, columns=columns).sort_values('Utile betting €', ascending=False)


def selections_performance(bets):
    """Controllo sulle selezioni delle multiple, solo per quelle con esito registrato.

    Non confondere le selezioni individuali con le scommesse: le doppie
    contano sempre UNA sola volta nei KPI economici.
    """
    view = enrich_bets(bets)
    rows = []
    for _, r in view[view['tipo'] == 'Multipla'].iterrows():
        for leg in (1, 2):
            result = r.get(f'esito_{leg}')
            event = r.get(f'evento_{leg}', '')
            if result in ('Vinta', 'Persa', 'Void') and str(event or '').strip():
                rows.append({'Esito': result, 'Evento': str(event),
                             'Scommessa ID': int(r['id']),
                             'Selezione': leg,
                             'Strategia': r['strategia']})
    if not rows:
        return {'total': 0, 'won': 0, 'lost': 0, 'void': 0, 'hit': None}
    won = sum(r['Esito'] == 'Vinta' for r in rows)
    lost = sum(r['Esito'] == 'Persa' for r in rows)
    void = sum(r['Esito'] == 'Void' for r in rows)
    return {'total': len(rows), 'won': won, 'lost': lost, 'void': void,
            'hit': (won / (won + lost)) if won + lost else None}


def export_excel(bets, costs, config):
    """Backup mantiene la colonna note originale con metadati incorporati."""
    out = BytesIO()
    enriched = enrich_bets(bets)
    with pd.ExcelWriter(out, engine='openpyxl') as writer:
        enriched.to_excel(writer, sheet_name='GIOCATE', index=False)
        costs.to_excel(writer, sheet_name='SPESE', index=False)
        pd.DataFrame([config]).to_excel(writer, sheet_name='CONFIG', index=False)
    out.seek(0)
    return out.getvalue()


def export_csv_backup(bets, costs, config):
    """Backup ZIP senza openpyxl: alternativa se fallisce il file Excel."""
    out = BytesIO()
    with zipfile.ZipFile(out, mode='w', compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('giocate.csv', enrich_bets(bets).to_csv(index=False))
        archive.writestr('spese.csv', costs.to_csv(index=False))
        archive.writestr('config.json', json.dumps(config, ensure_ascii=False, indent=2))
    out.seek(0)
    return out.getvalue()


def kpi_card(label, value, sub='', tone=''):
    cls = 'kpi-value'
    if tone == 'pos': cls += ' kpi-pos'
    if tone == 'neg': cls += ' kpi-neg'
    st.markdown(f'''<div class="kpi-card"><div class="kpi-label">{label}</div><div class="{cls}">{value}</div><div class="kpi-sub">{sub}</div></div>''', unsafe_allow_html=True)


def years_available(bets, costs):
    ys = []
    if len(bets): ys += bets['data'].dropna().dt.year.tolist()
    if len(costs): ys += costs['data'].dropna().dt.year.tolist()
    ys.append(date.today().year)
    return sorted(set(map(int, ys)), reverse=True)

MONTHS = [(1,'GEN'),(2,'FEB'),(3,'MAR'),(4,'APR'),(5,'MAG'),(6,'GIU'),(7,'LUG'),(8,'AGO'),(9,'SET'),(10,'OTT'),(11,'NOV'),(12,'DIC')]

def require_optional_password():
    """Protezione opzionale: per app pubbliche impostare app_password nei Secrets."""
    try:
        secret = str(st.secrets.get('app_password', '')).strip()
    except Exception:
        secret = ''
    if not secret:
        st.sidebar.warning(
            "Accesso senza password interna: se l’app è pubblica, "
            'imposta app_password nei Secrets oppure rendila privata.'
        )
        return
    if st.session_state.get('bm2_authenticated'):
        return
    st.title('Betting Manager - Accesso')
    supplied = st.text_input('Password', type='password', key='bm2_password')
    if st.button('Accedi', type='primary'):
        if hmac.compare_digest(supplied, secret):
            st.session_state['bm2_authenticated'] = True
            st.rerun()
        st.error('Password non corretta.')
    st.stop()


require_optional_password()
bets = load_bets()
costs = load_costs()
subscription_error = None
subscriptions = []
try:
    subscriptions, new_recurring_rows = sync_recurring_costs(
        costs, _sb_select, _sb_insert, _sb_update, normalize_costs
    )
    if new_recurring_rows:
        costs = load_costs()
except Exception as exc:
    subscription_error = f"{type(exc).__name__}: {exc}"
config = load_config()
capital = float(config.get('capitale_iniziale', 1000.0))

st.sidebar.markdown('## BETTRACK')
st.sidebar.caption('Performance · Bankroll · Costi')
page = st.sidebar.radio('Menu', ['Riepilogo','Mese','Nuova giocata','Nuova spesa','Storico','Impostazioni'], label_visibility='collapsed')
st.sidebar.divider()
st.sidebar.caption("Archivio: **Supabase Cloud**")

if subscription_error:
    st.warning(f"Rinnovi non completamente aggiornati: {subscription_error}. Verifica le spese prima di procedere.")

if page == 'Riepilogo':
    st.markdown("""
    <style>
    .home-heading{font-size:2rem;font-weight:850;letter-spacing:-.04em;color:#162842;margin:0}
    .home-desc{color:#8190a4;font-size:.84rem;margin:0 0 1.1rem}
    .home-label{font-size:.77rem;letter-spacing:.015em;color:#7a8aa0;font-weight:650}
    .home-number{font-size:clamp(1.3rem,2.1vw,1.9rem);font-weight:850;letter-spacing:-.04em;color:#142744;margin:.45rem 0}
    .home-positive{color:#13946b!important}.home-negative{color:#d1535b!important}
    .home-kpi{background:white;border:1px solid #e4e9f1;border-radius:13px;padding:17px 15px;min-height:122px}
    .home-accent{border-top:3px solid #5b7df0}
    .home-bankroll{background:linear-gradient(115deg,#182e53,#28508d);border-radius:13px;padding:19px 24px;color:white;margin:15px 0 24px}
    .home-bankroll-title{font-size:.82rem;color:#c6d6ee}
    .home-bankroll-amount{font-size:2rem;font-weight:850;letter-spacing:-.03em}
    .home-section{font-size:1.13rem;font-weight:800;margin:18px 0 5px;color:#213653}
    .home-white{background:white;border:1px solid #e4e9f1;border-radius:13px;padding:16px;margin-bottom:12px}
    .home-month{background:white;border:1px solid #e4e9f1;border-radius:12px;padding:13px 15px;min-height:132px}
    .home-month-name{font-size:.83rem;font-weight:750;color:#354861}
    .home-month-net{font-size:1.35rem;font-weight:830;margin:6px 0}
    .home-month-small{color:#8190a3;font-size:.76rem;margin-top:3px}
    .home-sum-title{font-size:.72rem;text-transform:uppercase;letter-spacing:.09em;color:#8492a8;font-weight:800}
    .home-summary-row{display:flex;justify-content:space-between;font-size:.85rem;padding:8px 0;border-bottom:1px solid #edf1f5;gap:8px}
    .home-summary-row span{color:#77859b}.home-summary-row strong{color:#243751}
    </style>
    """, unsafe_allow_html=True)

    head, selector = st.columns([5, 1.15], vertical_alignment="center")
    with head:
        st.markdown('<div class="app-eyebrow">DASHBOARD / PANORAMICA</div><div class="home-heading">La tua Home</div><div class="home-desc">Andamento economico e performance delle strategie</div>', unsafe_allow_html=True)
    with selector:
        available = years_available(bets, costs)
        years = [str(y) for y in available] + ["Tutti gli anni"]
        choice = st.selectbox("Periodo", years, index=0, key="home_year")
    year = None if choice == "Tutti gli anni" else int(choice)
    by = bets.copy() if year is None else bets[pd.to_datetime(bets["data"], errors="coerce").dt.year == year].copy()
    cy = costs.copy() if year is None else costs[pd.to_datetime(costs["data"], errors="coerce").dt.year == year].copy()
    m = metrics_for(by, cy, capital)
    snapshot = bankroll_snapshot(bets, capital, date(year, 12, 31) if year is not None else None)

    values = [
        ("Totale giocato", fmt_eur(m["total_staked"]), "Volume delle puntate", ""),
        ("Totale incassato", fmt_eur(m["total_return"]), "Ritorni delle giocate", ""),
        ("Utile betting", fmt_eur(m["betting_profit"]), "Prima degli abbonamenti", "home-positive" if m["betting_profit"] >= 0 else "home-negative"),
        ("Costi software", fmt_eur(m["total_costs"]), "Costi complessivi", "home-negative"),
        ("Risultato complessivo", fmt_eur(m["net_profit"]), "Netto dopo tutti i costi", "home-positive" if m["net_profit"] >= 0 else "home-negative"),
    ]
    for col, (label, amount, hint, tone) in zip(st.columns(5, gap="small"), values):
        with col:
            st.markdown(
                f'<div class="home-kpi {"home-accent" if label == "Risultato complessivo" else ""}">'
                f'<div class="home-label">{label}</div><div class="home-number {tone}">{amount}</div>'
                f'<div class="home-month-small">{hint}</div></div>', unsafe_allow_html=True
            )
    st.markdown(
        f'<div class="home-bankroll"><div class="home-bankroll-title">Bankroll betting · saldo fino al periodo selezionato</div>'
        f'<div class="home-bankroll-amount">{fmt_eur(snapshot["total"])}</div>'
        '<div style="font-size:.73rem;color:#bed0e9">I costi software sono pagati a parte e non vengono sottratti dal bankroll.</div></div>',
        unsafe_allow_html=True
    )
    if year is not None and year < date.today().year:
        st.caption("I saldi storici vengono ricostruiti utilizzando la data delle giocate registrate.")

    st.markdown('<div class="home-section">Andamento economico</div>', unsafe_allow_html=True)
    st.caption("Barre: risultato netto mensile · Linea: risultato netto cumulato.")
    monthly_rows = []
    if year is None:
        periods = sorted(set(
            list(pd.to_datetime(by["data"], errors="coerce").dropna().dt.to_period("M")) +
            list(pd.to_datetime(cy["data"], errors="coerce").dropna().dt.to_period("M"))
        ))
    else:
        periods = [pd.Period(f"{year}-{month:02d}", freq="M") for month in range(1, 13)]
    for period in periods:
        bm = by[pd.to_datetime(by["data"], errors="coerce").dt.to_period("M") == period]
        cm = cy[pd.to_datetime(cy["data"], errors="coerce").dt.to_period("M") == period]
        mm = metrics_for(bm, cm, 0)
        monthly_rows.append({
            "Periodo": str(period), "Mese": {1: "Gennaio", 2: "Febbraio", 3: "Marzo", 4: "Aprile", 5: "Maggio", 6: "Giugno", 7: "Luglio", 8: "Agosto", 9: "Settembre", 10: "Ottobre", 11: "Novembre", 12: "Dicembre"}[period.month],
            "Utile betting": mm["betting_profit"], "Costi": mm["total_costs"],
            "Netto": mm["net_profit"], "Giocate": mm["n_bets"],
        })
    monthly_df = pd.DataFrame(monthly_rows, columns=["Periodo", "Mese", "Utile betting", "Costi", "Netto", "Giocate"])
    left, right = st.columns([1.8, 1], gap="medium")
    with left:
        st.markdown('<div class="home-white">', unsafe_allow_html=True)
        if monthly_df.empty:
            st.info("Non ci sono ancora dati per il periodo selezionato.")
        else:
            import altair as alt
            graph = monthly_df.copy()
            graph["Progressivo"] = graph["Netto"].cumsum()
            base = alt.Chart(graph).encode(x=alt.X("Periodo:N", sort=None, title=None))
            bars = base.mark_bar(size=24, cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
                y=alt.Y("Netto:Q", title="Netto mensile (€)"),
                color=alt.condition("datum.Netto >= 0", alt.value("#30b48c"), alt.value("#e17b83")),
                tooltip=["Periodo", alt.Tooltip("Netto:Q", format=".2f"), "Giocate:Q"]
            )
            line = base.mark_line(point=True, color="#547be9", strokeWidth=2.8).encode(
                y=alt.Y("Progressivo:Q", title="Cumulato (€)"),
                tooltip=["Periodo", alt.Tooltip("Progressivo:Q", format=".2f")]
            )
            st.altair_chart(
                alt.layer(bars, line).resolve_scale(y="independent").properties(height=290),
                use_container_width=True
            )
            st.caption("Verde = netto positivo · Rosso = netto negativo · Blu = cumulato")
        st.markdown("</div>", unsafe_allow_html=True)
    with right:
        st.markdown(
            '<div class="home-white"><div class="home-section" style="margin:0 0 12px">Riepilogo '
            + (str(year) if year is not None else "complessivo") + '</div>'
            '<div class="home-sum-title">Volumi</div>'
            f'<div class="home-summary-row"><span>Numero giocate</span><strong>{m["n_bets"]}</strong></div>'
            f'<div class="home-summary-row"><span>Totale giocato</span><strong>{fmt_eur(m["total_staked"])}</strong></div>'
            f'<div class="home-summary-row"><span>Totale incassato</span><strong>{fmt_eur(m["total_return"])}</strong></div>'
            '<div class="home-sum-title" style="margin-top:22px">Risultati</div>'
            f'<div class="home-summary-row"><span>Utile betting</span><strong>{fmt_eur(m["betting_profit"])}</strong></div>'
            f'<div class="home-summary-row"><span>Costi software</span><strong>{fmt_eur(m["total_costs"])}</strong></div>'
            f'<div class="home-summary-row"><span>Risultato netto</span><strong>{fmt_eur(m["net_profit"])}</strong></div>'
            '</div>', unsafe_allow_html=True
        )
    st.markdown('<div class="home-section">Performance mensile</div>', unsafe_allow_html=True)
    st.caption("Netto, utile betting, costi e numero di scommesse per mese.")
    if monthly_df.empty:
        st.info("Ancora nessun mese da visualizzare.")
    else:
        display_months = monthly_df if year is not None else monthly_df.tail(12)
        for start in range(0, len(display_months), 4):
            cols = st.columns(4, gap="small")
            for col, (_, item) in zip(cols, display_months.iloc[start:start+4].iterrows()):
                with col:
                    month_label = item["Mese"] if year is not None else item["Periodo"]
                    tone = "home-positive" if item["Netto"] >= 0 else "home-negative"
                    st.markdown(
                        f'<div class="home-month"><div class="home-month-name">{month_label} '
                        f'<span style="float:right;color:#9aa8b8;font-size:.7rem">{int(item["Giocate"])} giocate</span></div>'
                        f'<div class="home-month-net {tone}">{fmt_eur(item["Netto"])}</div>'
                        f'<div class="home-month-small">Betting: {fmt_eur(item["Utile betting"])}</div>'
                        f'<div class="home-month-small">Costi: {fmt_eur(item["Costi"])}</div></div>',
                        unsafe_allow_html=True
                    )

    st.markdown('<div class="home-section">Performance per strategia</div>', unsafe_allow_html=True)
    st.caption("Le categorie PRE-MATCH, LIVE e ALTRO comprendono tutte le rispettive tipologie. "
               "Le scommesse storiche senza categoria restano Non classificate. "
               "Il ROI esclude gli abbonamenti.")
    classified = enrich_bets(by)
    strategy_rows = []
    for category in ["PRE-MATCH", "LIVE", "ALTRO", "Non classificata"]:
        subset = classified[classified["strategia"] == category]
        result = metrics_for(subset, pd.DataFrame(columns=COST_COLUMNS), 0)
        strategy_rows.append({
            "Categoria": category,
            "Giocate": result["n_bets"],
            "Puntato €": round(result["total_staked"], 2),
            "Quota media": round(result["avg_odds"], 2) if result["avg_odds"] else None,
            "Hit rate %": round(result["hit"] * 100, 1) if result["won"] + result["lost"] else None,
            "Utile betting €": round(result["betting_profit"], 2),
            "ROI %": round(result["roi_bet"] * 100, 1) if result["total_staked"] else None,
        })
    if not any(r["Giocate"] for r in strategy_rows[-1:]):
        strategy_rows = strategy_rows[:3]
    st.dataframe(
        pd.DataFrame(strategy_rows), hide_index=True, use_container_width=True,
        column_config={
            "Puntato €": st.column_config.NumberColumn(format="%.2f €"),
            "Quota media": st.column_config.NumberColumn(format="%.2f"),
            "Hit rate %": st.column_config.NumberColumn(format="%.1f%%"),
            "Utile betting €": st.column_config.NumberColumn(format="%.2f €"),
            "ROI %": st.column_config.NumberColumn(format="%.1f%%"),
        },
    )

elif page == 'Mese':
    st.markdown('''<div class="app-header"><div class="app-eyebrow">ANALISI MENSILE</div><div class="app-header-title">Dettaglio mensile</div><div class="app-header-sub">Giocate, rendimento e costi del periodo selezionato.</div></div>''', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1: year = st.selectbox('Anno', years_available(bets, costs), index=0)
    with c2: month_name = st.selectbox('Mese', [x[1] for x in MONTHS], index=date.today().month-1)
    month = dict((lab,n) for n,lab in MONTHS)[month_name]
    bm = bets[(pd.to_datetime(bets['data'], errors='coerce').dt.year == year) & (pd.to_datetime(bets['data'], errors='coerce').dt.month == month)].copy()
    cm = costs[(pd.to_datetime(costs['data'], errors='coerce').dt.year == year) & (pd.to_datetime(costs['data'], errors='coerce').dt.month == month)].copy()
    m = metrics_for(bm, cm, capital)
    cols = st.columns(6)
    with cols[0]: kpi_card('Giocato', fmt_eur(m['total_staked']), f"{m['n_bets']} giocate")
    with cols[1]: kpi_card('Incassato', fmt_eur(m['total_return']))
    with cols[2]: kpi_card('Utile betting', fmt_eur(m['betting_profit']), fmt_pct(m['roi_bet']), 'pos' if m['betting_profit']>=0 else 'neg')
    with cols[3]: kpi_card('Costi', fmt_eur(m['total_costs']))
    with cols[4]: kpi_card('Risultato complessivo', fmt_eur(m['net_profit']), 'Betting meno costi esterni', 'pos' if m['net_profit']>=0 else 'neg')
    with cols[5]: kpi_card('Hit rate', fmt_pct(m['hit']), f"Quota media {m['avg_odds']:.2f}" if m['avg_odds'] else 'Quota media -')
    st.subheader('Performance delle strategie')
    st.caption('Il ROI betting esclude i costi software. Lo storico non etichettato resta Non classificata.')
    st.dataframe(strategy_performance(bm), hide_index=True, use_container_width=True)
    stats_selections = selections_performance(bm)
    if stats_selections['total']:
        st.caption(
            f"Multiple: {stats_selections['won']} selezioni vinte, "
            f"{stats_selections['lost']} perse e {stats_selections['void']} void "
            f"({stats_selections['total']} selezioni registrate). "
            "Il conteggio non cambia il numero delle giocate."
        )
    st.subheader('Giocate del mese')
    if bm.empty:
        st.info('Nessuna giocata nel mese selezionato.')
    else:
        show = enrich_bets(bm).sort_values('data', ascending=False).copy()
        show['data'] = pd.to_datetime(show['data'], errors='coerce').dt.strftime('%d/%m/%Y')
        st.dataframe(
            show[['data','descrizione','strategia','tipo','quota','stake',
                  'esito','ritorno','profitto','esito_1','esito_2','note_leggibili']],
            hide_index=True, use_container_width=True,
        )
    st.subheader('Costi del mese')
    if cm.empty: st.info('Nessun costo nel mese selezionato.')
    else:
        show = cm.sort_values('data', ascending=False).copy(); show['data'] = pd.to_datetime(show['data'], errors='coerce').dt.strftime('%d/%m/%Y')
        st.dataframe(show[['data','servizio','categoria','importo','periodicita','note']], hide_index=True, use_container_width=True)

elif page == 'Nuova giocata':
    st.markdown('''<div class="app-header"><div class="app-eyebrow">REGISTRO</div><div class="app-header-title">Nuova giocata</div><div class="app-header-sub">Inserimento rapido di singole e multiple.</div></div>''', unsafe_allow_html=True)
    st.caption('Singola: un evento. Multipla: inserisci separatamente le due selezioni; nello storico resta una sola giocata.')

    tipo = st.radio('Tipo giocata', ['Multipla','Singola'], horizontal=True, key='new_bet_type')
    strategy = st.selectbox('Strategia', STRATEGIES, key='new_bet_strategy',
                            help='Anche le vecchie giocate possono essere classificate dallo Storico.')

    c1, c2 = st.columns([1,1])
    with c1:
        d = st.date_input('Data', value=date.today(), key='new_bet_date')
    with c2:
        stake = st.number_input('Importo giocato (€)', min_value=0.0, value=10.0, step=1.0, key='new_bet_stake')

    if tipo == 'Singola':
        st.markdown('### Selezione')
        s1, s2 = st.columns([3,1])
        with s1:
            evento_1 = st.text_input('Scommessa', placeholder='Es. Inter - Roma · Over 2.5', key='single_event')
        with s2:
            quota_1 = st.number_input('Quota', min_value=1.00, value=1.70, step=0.01, key='single_odds')
        leg_1 = st.selectbox('Esito della selezione', LEG_RESULTS, key='single_leg_result')
        leg_2 = 'Non registrato'
        evento_2 = ''
        quota_2 = 0.0
        odds = float(quota_1)
        desc = evento_1.strip()
    else:
        st.markdown('### Prima scommessa')
        a1, a2 = st.columns([3,1])
        with a1:
            evento_1 = st.text_input('Scommessa 1', placeholder='Es. Inter - Roma · Over 2.5', key='multi_event_1')
        with a2:
            quota_1 = st.number_input('Quota 1', min_value=1.00, value=1.30, step=0.01, key='multi_odds_1')

        leg_1 = st.selectbox('Esito prima selezione', LEG_RESULTS, key='multi_leg_1')

        st.markdown('### Seconda scommessa')
        b1, b2 = st.columns([3,1])
        with b1:
            evento_2 = st.text_input('Scommessa 2', placeholder='Es. Milan - Lazio · Under 3.5', key='multi_event_2')
        with b2:
            quota_2 = st.number_input('Quota 2', min_value=1.00, value=1.30, step=0.01, key='multi_odds_2')

        leg_2 = st.selectbox('Esito seconda selezione', LEG_RESULTS, key='multi_leg_2')
        odds = float(quota_1) * float(quota_2)
        desc_parts = [x.strip() for x in [evento_1, evento_2] if x.strip()]
        desc = ' + '.join(desc_parts)
        st.metric('Quota totale multipla', f'{odds:.2f}')

    result = st.selectbox('Esito', ['Aperta','Vinta','Persa','Cashout','Void'], key='new_bet_result')
    cashout_value = st.number_input(
        'Importo incassato / cashout (€)', min_value=0.0, value=0.0, step=1.0,
        disabled=(result != 'Cashout'), key='new_bet_cashout'
    )
    note = st.text_input('Note', placeholder='Facoltative', key='new_bet_note')

    if result == 'Vinta':
        preview_ret = float(stake) * float(odds)
    elif result == 'Persa':
        preview_ret = 0.0
    elif result == 'Cashout':
        preview_ret = float(cashout_value)
    elif result == 'Void':
        preview_ret = float(stake)
    else:
        preview_ret = 0.0
    preview_profit = 0.0 if result == 'Aperta' else preview_ret - float(stake)

    p1,p2,p3 = st.columns(3)
    p1.metric('Quota giocata', f'{odds:.2f}')
    p2.metric('Incasso calcolato', fmt_eur(preview_ret))
    p3.metric('Profitto calcolato', fmt_eur(preview_profit))

    valid = bool(evento_1.strip()) and (tipo == 'Singola' or bool(evento_2.strip()))
    if st.button('Salva giocata', type='primary', use_container_width=True, key='save_new_bet'):
        if not valid:
            st.error('Inserisci tutte le scommesse prima di salvare.')
        else:
            row = {
                'data': pd.Timestamp(d), 'descrizione': desc,
                'tipo': tipo, 'quota': float(odds), 'stake': float(stake), 'esito': result,
                'ritorno': float(preview_ret), 'profitto': float(preview_profit),
                'note': pack_bet_note(note.strip(), strategy, leg_1, leg_2),
                'evento_1': evento_1.strip(), 'quota_1': float(quota_1),
                'evento_2': evento_2.strip(), 'quota_2': float(quota_2)
            }
            try:
                _sb_insert('giocate', _bet_payload(row))
            except Exception as exc:
                st.error(f'Impossibile salvare la giocata: {exc}')
            else:
                st.success(f'Giocata salvata. Quota {odds:.2f} · Profitto {fmt_eur(preview_profit)}')

elif page == 'Nuova spesa':
    st.markdown('''<div class="app-header"><div class="app-eyebrow">COSTI</div><div class="app-header-title">Nuova spesa / abbonamento</div><div class="app-header-sub">Registra i costi collegati all’attività betting.</div></div>''', unsafe_allow_html=True)
    with st.form('new_cost', clear_on_submit=True):
        c1,c2,c3 = st.columns(3)
        with c1:
            d = st.date_input('Data', value=date.today())
            servizio = st.text_input('Servizio', placeholder='Es. FootyStats')
        with c2:
            categoria = st.selectbox('Categoria', ['Software / Stats','Hosting','Abbonamento','Altro'])
            importo = st.number_input('Importo (€)', min_value=0.0, value=0.0, step=1.0)
        with c3:
            periodicita = st.selectbox('Periodicità', ['Una tantum','Mensile','Trimestrale','Semestrale','Annuale'])
            note = st.text_input('Note', placeholder='Facoltative')
        submitted = st.form_submit_button('Salva spesa', type='primary', use_container_width=True)
    if submitted:
        row = {'data':pd.Timestamp(d),'servizio':servizio.strip(),'categoria':categoria,'importo':float(importo),'periodicita':periodicita,'note':note.strip()}
        try:
            _sb_insert('spese', _cost_payload(row))
        except Exception as exc:
            st.error(f'Impossibile salvare la spesa: {exc}')
        else:
            st.success('Spesa salvata. Gli abbonamenti periodici saranno rinnovati alle scadenze successive.')
            st.rerun()

    st.divider()
    st.subheader('Gestione abbonamenti automatici')
    st.caption('Le spese con periodicita mensile, trimestrale, semestrale o annuale vengono '
               'registrate automaticamente quando apri il programma, alla scadenza. '
               'Non vengono addebitati mesi futuri.')
    if subscription_error:
        st.warning('Le impostazioni delle ricorrenze non sono disponibili finche non viene risolto l’errore mostrato in alto.')
    elif not subscriptions:
        st.info('Non ci sono ancora abbonamenti ricorrenti. Registra una spesa con periodicita diversa da Una tantum.')
    else:
        for subscription in subscriptions:
            sid = int(subscription['id'])
            title = f"{subscription['servizio']} · {subscription['periodicita']} · {fmt_eur(subscription['importo'])}"
            with st.expander(title, expanded=False):
                st.caption(f"Prima scadenza registrata: {subscription['anchor_date']}. "
                           "Le modifiche non cambiano i costi gia contabilizzati.")
                with st.form(f"subscription_form_{sid}"):
                    col_amount, col_active = st.columns(2)
                    with col_amount:
                        future_amount = st.number_input(
                            'Importo delle prossime scadenze (€)', min_value=0.0,
                            value=float(subscription['importo']), step=1.0,
                            key=f"subscription_amount_{sid}"
                        )
                    with col_active:
                        future_active = st.checkbox(
                            'Abbonamento attivo', value=bool(subscription.get('active', True)),
                            key=f"subscription_active_{sid}"
                        )
                    submit_sub = st.form_submit_button('Salva impostazioni abbonamento')
                if submit_sub:
                    try:
                        save_subscription(subscription, future_amount, future_active, _sb_select, _sb_update)
                    except Exception as exc:
                        st.error(f"Impossibile aggiornare l'abbonamento: {exc}")
                    else:
                        st.success('Impostazioni salvate. Le nuove regole valgono per i prossimi rinnovi.')
                        st.rerun()

elif page == 'Storico':
    st.markdown('''<div class="app-header"><div class="app-eyebrow">ARCHIVIO</div><div class="app-header-title">Storico</div><div class="app-header-sub">Consulta, modifica o elimina le registrazioni salvate.</div></div>''', unsafe_allow_html=True)
    tab1, tab2 = st.tabs(['Giocate','Costi / abbonamenti'])

    with tab1:
        if bets.empty:
            st.info('Nessuna giocata.')
        else:
            years = ['Tutti'] + [str(y) for y in years_available(bets, costs)]
            fy = st.selectbox('Anno', years, key='hist_bet_year')
            fb = bets.copy()
            if fy != 'Tutti':
                fb = fb[pd.to_datetime(fb['data'], errors='coerce').dt.year == int(fy)]

            fb = fb.sort_values('data', ascending=False).copy()
            fb_view = enrich_bets(fb)
            fb_view['data'] = pd.to_datetime(fb_view['data'], errors='coerce').dt.strftime('%d/%m/%Y')
            st.dataframe(
                fb_view[['id','data','descrizione','strategia','tipo','quota','stake',
                         'esito','ritorno','profitto','evento_1','quota_1','esito_1',
                         'evento_2','quota_2','esito_2','note_leggibili']],
                hide_index=True, use_container_width=True, height=400,
            )

            st.divider()
            st.subheader('Modifica giocata salvata')
            st.caption('Seleziona una giocata, modifica i campi e premi Salva modifiche.')

            edit_source = bets.sort_values(['data','id'], ascending=[False,False]).copy()
            edit_ids = edit_source['id'].astype(int).tolist()

            def _edit_label(_id):
                rr = edit_source[edit_source['id'] == int(_id)].iloc[0]
                try:
                    ds = pd.to_datetime(rr['data']).strftime('%d/%m/%Y')
                except Exception:
                    ds = '-'
                return f"#{int(_id)} · {ds} · {rr['descrizione']} · {rr['esito']}"

            selected_id = st.selectbox(
                'Giocata da modificare',
                edit_ids,
                format_func=_edit_label,
                key='edit_bet_id'
            )

            current = bets[bets['id'] == int(selected_id)].iloc[0]
            sid = int(selected_id)
            cur_strategy, cur_leg_1, cur_leg_2, cur_clean_note = split_bet_note(current.get('note'))

            # Dati delle singole selezioni, disponibili per le nuove giocate.
            cur_evento_1 = str(current.get('evento_1', '') or '')
            cur_evento_2 = str(current.get('evento_2', '') or '')
            cur_quota_1 = float(pd.to_numeric(pd.Series([current.get('quota_1', 0)]), errors='coerce').fillna(0).iloc[0])
            cur_quota_2 = float(pd.to_numeric(pd.Series([current.get('quota_2', 0)]), errors='coerce').fillna(0).iloc[0])

            # Chiavi dipendenti dall'ID: quando cambi giocata, i campi
            # si aggiornano davvero con i valori della giocata selezionata.
            current_date = pd.to_datetime(current['data'], errors='coerce')
            if pd.isna(current_date):
                current_date = pd.Timestamp(date.today())

            e1,e2,e3 = st.columns(3)
            with e1:
                edit_date = st.date_input(
                    'Data',
                    value=current_date.date(),
                    key=f'edit_date_{sid}'
                )
                edit_type = st.selectbox(
                    'Tipo',
                    ['Multipla','Singola'],
                    index=0 if str(current['tipo']) == 'Multipla' else 1,
                    key=f'edit_type_{sid}'
                )

            with e2:
                edit_desc = st.text_input(
                    'Descrizione',
                    value=str(current['descrizione'] or ''),
                    key=f'edit_desc_{sid}'
                )
                edit_odds = st.number_input(
                    'Quota',
                    min_value=1.00,
                    value=float(current['quota'] or 1.0),
                    step=0.01,
                    key=f'edit_odds_{sid}'
                )

            with e3:
                edit_stake = st.number_input(
                    'Importo giocato (€)',
                    min_value=0.0,
                    value=float(current['stake'] or 0.0),
                    step=1.0,
                    key=f'edit_stake_{sid}'
                )
                result_options = ['Aperta','Vinta','Persa','Cashout','Void']
                cur_res = str(current['esito'] or 'Aperta')
                if cur_res not in result_options:
                    cur_res = 'Aperta'
                edit_result = st.selectbox(
                    'Esito',
                    result_options,
                    index=result_options.index(cur_res),
                    key=f'edit_result_{sid}'
                )

            default_cashout = float(current['ritorno'] or 0.0) if edit_result == 'Cashout' else 0.0
            edit_cashout = st.number_input(
                'Importo incassato / cashout (€)',
                min_value=0.0,
                value=default_cashout,
                step=1.0,
                disabled=(edit_result != 'Cashout'),
                key=f'edit_cashout_{sid}',
                help='Si abilita solo con esito Cashout.'
            )

            edit_strategy = st.selectbox(
                'Strategia',
                STRATEGIES,
                index=STRATEGIES.index(cur_strategy),
                key=f'edit_strategy_{sid}',
            )
            with st.expander('Dettaglio selezioni della giocata', expanded=False):
                sel_1, odd_1 = st.columns([3, 1])
                with sel_1:
                    edit_evento_1 = st.text_input('Prima selezione', value=cur_evento_1,
                                                 key=f'edit_evento_1_{sid}')
                with odd_1:
                    edit_quota_1 = st.number_input('Quota prima selezione',
                                                  min_value=0.0, value=cur_quota_1,
                                                  step=0.01, key=f'edit_quota_1_{sid}')
                edit_leg_1 = st.selectbox('Esito prima selezione', LEG_RESULTS,
                                          index=LEG_RESULTS.index(cur_leg_1),
                                          key=f'edit_leg_1_{sid}')
                if edit_type == 'Multipla':
                    sel_2, odd_2 = st.columns([3, 1])
                    with sel_2:
                        edit_evento_2 = st.text_input('Seconda selezione', value=cur_evento_2,
                                                     key=f'edit_evento_2_{sid}')
                    with odd_2:
                        edit_quota_2 = st.number_input('Quota seconda selezione',
                                                      min_value=0.0, value=cur_quota_2,
                                                      step=0.01, key=f'edit_quota_2_{sid}')
                    edit_leg_2 = st.selectbox('Esito seconda selezione', LEG_RESULTS,
                                              index=LEG_RESULTS.index(cur_leg_2),
                                              key=f'edit_leg_2_{sid}')
                    if edit_quota_1 > 0 and edit_quota_2 > 0:
                        theoretical = edit_quota_1 * edit_quota_2
                        if abs(theoretical - edit_odds) > 0.02:
                            st.caption(
                                f'Quote delle selezioni: prodotto {theoretical:.2f}. '
                                f'Quota reale registrata: {edit_odds:.2f}. '
                                'La quota reale non viene modificata automaticamente.'
                            )
                else:
                    edit_evento_2, edit_quota_2, edit_leg_2 = '', 0.0, 'Non registrato'

            edit_note = st.text_input(
                'Note',
                value=cur_clean_note,
                key=f'edit_note_{sid}',
            )

            if edit_result == 'Vinta':
                edit_ret = float(edit_stake) * float(edit_odds)
            elif edit_result == 'Persa':
                edit_ret = 0.0
            elif edit_result == 'Cashout':
                edit_ret = float(edit_cashout)
            elif edit_result == 'Void':
                edit_ret = float(edit_stake)
            else:
                edit_ret = 0.0

            edit_profit = 0.0 if edit_result == 'Aperta' else edit_ret - float(edit_stake)

            ep1, ep2 = st.columns(2)
            ep1.metric('Incasso calcolato', fmt_eur(edit_ret))
            ep2.metric('Profitto calcolato', fmt_eur(edit_profit))

            if st.button('Salva modifiche', type='primary', use_container_width=True, key=f'save_edit_{sid}'):
                updated = current.to_dict()
                updated.update({
                    'data': pd.Timestamp(edit_date),
                    'descrizione': edit_desc.strip(),
                    'tipo': edit_type,
                    'quota': float(edit_odds),
                    'stake': float(edit_stake),
                    'esito': edit_result,
                    'ritorno': float(edit_ret),
                    'profitto': float(edit_profit),
                    'note': pack_bet_note(edit_note, edit_strategy, edit_leg_1, edit_leg_2),
                    'evento_1': edit_evento_1.strip(),
                    'quota_1': float(edit_quota_1),
                    'evento_2': edit_evento_2.strip(),
                    'quota_2': float(edit_quota_2),
                })
                try:
                    _sb_update('giocate', sid, _bet_payload(updated))
                except Exception as exc:
                    st.error(f'Impossibile aggiornare la giocata: {exc}')
                else:
                    st.success('Giocata aggiornata correttamente.')
                    st.rerun()

            st.divider()
            st.subheader('Elimina giocata')
            st.caption('La cancellazione rimuove definitivamente la giocata selezionata dal registro.')

            delete_confirm = st.checkbox(
                'Confermo di voler eliminare questa giocata',
                key=f'delete_confirm_{sid}'
            )
            if st.button(
                '🗑️ Elimina giocata',
                disabled=not delete_confirm,
                use_container_width=True,
                key=f'delete_bet_{sid}'
            ):
                try:
                    _sb_delete('giocate', sid)
                except Exception as exc:
                    st.error(f'Impossibile eliminare la giocata: {exc}')
                else:
                    st.success('Giocata eliminata.')
                    st.rerun()

    with tab2:
        if costs.empty:
            st.info('Nessun costo.')
        else:
            years = ['Tutti'] + [str(y) for y in years_available(bets, costs)]
            fy = st.selectbox('Anno', years, key='hist_cost_year')
            fc = costs.copy()
            if fy != 'Tutti':
                fc = fc[pd.to_datetime(fc['data'], errors='coerce').dt.year == int(fy)]

            fc_view = fc.sort_values('data', ascending=False).copy()
            fc_view['data'] = pd.to_datetime(fc_view['data'], errors='coerce').dt.strftime('%d/%m/%Y')
            st.dataframe(fc_view, hide_index=True, use_container_width=True, height=400)

            st.divider()
            st.subheader('Modifica spesa / abbonamento')
            st.caption('Seleziona una voce salvata, modifica i campi e premi Salva modifiche.')

            edit_cost_source = costs.sort_values(['data','id'], ascending=[False,False]).copy()
            edit_cost_ids = edit_cost_source['id'].astype(int).tolist()

            def _edit_cost_label(_id):
                rr = edit_cost_source[edit_cost_source['id'] == int(_id)].iloc[0]
                try:
                    ds = pd.to_datetime(rr['data']).strftime('%d/%m/%Y')
                except Exception:
                    ds = '-'
                return f"#{int(_id)} · {ds} · {rr['servizio']} · {fmt_eur(rr['importo'])}"

            selected_cost_id = st.selectbox(
                'Spesa / abbonamento da modificare',
                edit_cost_ids,
                format_func=_edit_cost_label,
                key='edit_cost_id'
            )

            current_cost = costs[costs['id'] == int(selected_cost_id)].iloc[0]
            cost_sid = int(selected_cost_id)

            current_cost_date = pd.to_datetime(current_cost['data'], errors='coerce')
            if pd.isna(current_cost_date):
                current_cost_date = pd.Timestamp(date.today())

            c1, c2, c3 = st.columns(3)
            with c1:
                edit_cost_date = st.date_input(
                    'Data',
                    value=current_cost_date.date(),
                    key=f'edit_cost_date_{cost_sid}'
                )
                edit_service = st.text_input(
                    'Servizio',
                    value=str(current_cost['servizio'] or ''),
                    key=f'edit_service_{cost_sid}'
                )

            with c2:
                categories = ['Software / Stats','Hosting','Abbonamento','Altro']
                current_category = str(current_cost['categoria'] or 'Altro')
                if current_category not in categories:
                    current_category = 'Altro'

                edit_category = st.selectbox(
                    'Categoria',
                    categories,
                    index=categories.index(current_category),
                    key=f'edit_category_{cost_sid}'
                )
                edit_amount = st.number_input(
                    'Importo (€)',
                    min_value=0.0,
                    value=float(current_cost['importo'] or 0.0),
                    step=1.0,
                    key=f'edit_amount_{cost_sid}'
                )

            with c3:
                periodicities = ['Una tantum','Mensile','Trimestrale','Semestrale','Annuale']
                current_periodicity = str(current_cost['periodicita'] or 'Una tantum')
                if current_periodicity not in periodicities:
                    current_periodicity = 'Una tantum'

                edit_periodicity = st.selectbox(
                    'Periodicità',
                    periodicities,
                    index=periodicities.index(current_periodicity),
                    key=f'edit_periodicity_{cost_sid}'
                )
                edit_cost_note = st.text_input(
                    'Note',
                    value=str(current_cost['note'] or ''),
                    key=f'edit_cost_note_{cost_sid}'
                )

            if st.button(
                'Salva modifiche spesa',
                type='primary',
                use_container_width=True,
                key=f'save_cost_edit_{cost_sid}'
            ):
                updated_cost = current_cost.to_dict()
                updated_cost.update({
                    'data': pd.Timestamp(edit_cost_date),
                    'servizio': edit_service.strip(),
                    'categoria': edit_category,
                    'importo': float(edit_amount),
                    'periodicita': edit_periodicity,
                    'note': edit_cost_note.strip(),
                })
                try:
                    _sb_update('spese', cost_sid, _cost_payload(updated_cost))
                except Exception as exc:
                    st.error(f'Impossibile aggiornare la spesa: {exc}')
                else:
                    st.success('Spesa / abbonamento aggiornata correttamente.')
                    st.rerun()

            st.divider()
            st.subheader('Elimina spesa / abbonamento')
            st.caption('La cancellazione rimuove definitivamente la voce selezionata dal registro.')

            delete_cost_confirm = st.checkbox(
                'Confermo di voler eliminare questa spesa / abbonamento',
                key=f'delete_cost_confirm_{cost_sid}'
            )

            if st.button(
                '🗑️ Elimina spesa / abbonamento',
                disabled=not delete_cost_confirm,
                use_container_width=True,
                key=f'delete_cost_{cost_sid}'
            ):
                try:
                    _sb_delete('spese', cost_sid)
                except Exception as exc:
                    st.error(f'Impossibile eliminare la spesa: {exc}')
                else:
                    st.success('Spesa / abbonamento eliminata.')
                    st.rerun()

else:
    st.markdown('''<div class="app-header"><div class="app-eyebrow">CONFIGURAZIONE</div><div class="app-header-title">Impostazioni</div><div class="app-header-sub">Capitale iniziale, archivio e backup.</div></div>''', unsafe_allow_html=True)
    st.subheader('Capitale iniziale delle scommesse')
    st.caption(
        "I costi software sono pagati a parte e non vengono sottratti al bankroll. "
        "La modifica del capitale iniziale cambia il saldo teorico, "
        "ma non i profitti e le perdite delle giocate."
    )
    if st.session_state.get('bm_config_warning'):
        st.warning(st.session_state['bm_config_warning'])
    new_capital = st.number_input(
        'Capitale iniziale (€)', min_value=0.0, value=float(capital),
        step=50.0, format='%.2f',
    )
    if st.button('Salva capitale iniziale', type='primary'):
        try:
            save_config({'capitale_iniziale': float(new_capital)})
        except Exception as exc:
            st.error(
                "Non è stato possibile aggiornare il capitale su Supabase. "
                f"Dettaglio: {type(exc).__name__}: {exc}. "
                "Controlla i permessi di UPDATE/INSERT della tabella config e le policy RLS."
            )
        else:
            st.session_state.pop('bm_config_warning', None)
            st.success('Capitale iniziale aggiornato e salvato su Supabase.')
            st.rerun()

    st.divider()
    st.subheader('Backup dei dati')
    st.caption('Il backup Excel contiene giocate, spese e configurazione del capitale.')
    try:
        excel_data = export_excel(bets, costs, config)
    except Exception as exc:
        st.error(
            "Backup Excel non disponibile: "
            f"{type(exc).__name__}: {exc}. "
            "Il download ZIP qui sotto è un'alternativa di sicurezza."
        )
    else:
        st.download_button(
            'Scarica backup Excel',
            data=excel_data,
            file_name=f'Betting_Manager_Backup_{date.today().isoformat()}.xlsx',
            mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            use_container_width=True,
        )
    st.download_button(
        'Scarica backup alternativo ZIP',
        data=export_csv_backup(bets, costs, config),
        file_name=f'Betting_Manager_Backup_{date.today().isoformat()}.zip',
        mime='application/zip',
        use_container_width=True,
    )
    st.divider()
    st.success('Archivio Supabase Cloud attivo.')
    st.caption('Le giocate, le spese e il capitale sono salvati su Supabase. I costi software restano separati dal bankroll.')
