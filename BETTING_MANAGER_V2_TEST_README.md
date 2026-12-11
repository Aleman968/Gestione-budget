# Betting Manager V2 TEST - revisione 11 dicembre 2026

**Versione originale:** branch \`main\`, file \`Betting_Manager_v1_9_1_supabase_fix.py\`, completamente invariata.

**Versione di prova:** branch \`betting-manager-v2-test-20261211\`, stesso file di ingresso.
Non unirla a \`main\` prima di avere provato il suo funzionamento su un database
Supabase separato. Non è stato toccato il database reale.

## Modifiche

1. **Cashout inclusi:** entrano nel totale giocato, ritorni, profitti e perdite.
   La percentuale di vincita continua a usare soltanto Vinta/Persa; Void e Cashout
   non contano come vittorie o sconfitte.
2. **Costi esterni:** l'utile betting considera soltanto i risultati delle
   giocate. Il risultato complessivo = utile betting - abbonamenti/spese.
3. **Bankroll:** capitale iniziale + utile betting realizzato fino alla data.
   I costi software non vengono sottratti. Disponibile = bankroll - stake delle
   scommesse ancora aperte. Gli importi delle aperte sono vincolati.
4. **Dashboard:** utile betting, costi e netto distinti nel riepilogo annuale,
   grafico cumulativo e riquadri mensili. Rendimento per strategia nel riepilogo
   e nel dettaglio mensile.
5. **Strategia:** PRE-MATCH, LIVE, ALTRO, Non classificata. Le vecchie giocate
   non vengono etichettate arbitrariamente: rimangono Non classificata, ma
   possono essere aggiornate da Storico > Modifica giocata.
6. **Multiple:** la doppia rimane UNA giocata economica. Si possono registrare
   gli esiti di ciascuna delle due selezioni e visualizzarne una sintesi.
7. **Supabase:** salva/modifica/elimina soltanto la riga coinvolta; il vecchio
   sistema che riscriveva l'intera tabella è stato rimosso. Una risposta senza
   righe modificate è segnalata come errore.
8. **Backup:** esportazione Excel con note originali + colonne interpretate
   strategia/esiti; i dati originali restano leggibili.
9. **Sicurezza applicativa:** password facoltativa via secret \`app_password\`;
   se non impostata compare un avviso. RLS e permessi effettivi Supabase
   vanno controllati nel progetto Supabase e non possono essere certificati
   dal solo codice.

## Nessuna migrazione del database

Le informazioni nuove vengono codificate nella colonna \`note\` preesistente,
per esempio \`[BM2|PRE-MATCH|Vinta|Persa] Mia nota\`, e vengono mostrate
nell'interfaccia come campi separati. In questo modo rimangono compatibili i
record esistenti senza richiedere nuove colonne o tabelle.

Le vecchie note non vengono alterate fino a una modifica esplicita della
giocata. Se la stessa riga viene modificata dalla vecchia app e la nota
viene cambiata manualmente, l'etichetta potrebbe andare perduta:
usare una sola versione per la gestione attiva dopo il rilascio.

## Prova in sicurezza

Di default la branch TEST è **SOLA LETTURA**, inclusa la modifica del capitale.

Per verificare le funzioni di salvataggio:
1. Configurare una seconda app Streamlit che punti a questo branch e file.
2. Collegarla preferibilmente a un progetto Supabase di prova (stesse tabelle
   e struttura dell'app attuale; usare una copia anonima dei dati, non dati reali).
3. Impostare nei Secrets \`bm_v2_enable_writes = true\` **solo sulla app TEST**
   e **solo** dopo essersi assicurati che punti al database di prova.
4. Se l'app è raggiungibile da altri utenti, impostare inoltre
   \`app_password = "password scelta fuori dal codice"\` oppure limitare
   l'accesso tramite la piattaforma. Non inserire mai le credenziali su GitHub.

Se manca \`bm_v2_enable_writes\`, inserimenti, modifiche, eliminazioni e variazioni
capitale risultano bloccati, ma le analisi sono consultabili.

Il riepilogo dei periodi passati è approssimato: il database tiene la **data
della giocata**, non la data effettiva di liquidazione, perciò la situazione
passata delle scommesse aperte non è ricostruibile in modo perfetto.
La periodicità delle spese è descrittiva; non vengono generati addebiti automatici.

## Test automatici

GitHub Actions esegue il controllo di sintassi e gli unit test senza entrare
nel database Supabase. Non verifica ancora l'app nel browser, l'interfaccia
Streamlit, né la corretta configurazione delle policy RLS.

Per la prima attivazione definitiva: test manuale su ambiente isolato,
backup del database, revisione RLS, poi eventuale merge su main.
