# Changelog — DA-Proxcheck

Cosa è cambiato e **perché**, per chi non usa git. Più recenti in alto.

## [Non rilasciato] — 2026-12-29 — Secondo giro di revisione: rilievi falsi e controlli muti

- **Rete di migrazione**: Proxmox la restituisce come oggetto e lo strumento cercava un testo. Rete uguale a quella di corosync e
  traffico in chiaro non si segnalavano. Se le opzioni non si leggono, ora il controllo tace.
- **Firewall**: sull'host `enable` assente vale acceso, non spento; la politica in ingresso si legge dal cluster. Sono riconosciute
  la macro SSH, gli intervalli di porte, le regole spente e l'IPSet `management`. «Ci si chiude fuori» passa da bloccante a da
  valutare, perché Proxmox apre da solo alla propria rete locale.
- **Una macchina non letta non riceve consigli**: prima ogni valore predefinito diventava un rilievo, con il comando pronto. Un nodo
  che non ha risposto non è più «diverso» dagli altri, e i nodi per l'alta affidabilità si contano dal cluster.
- **Il rapporto dichiara le letture fallite**: stavano solo nell'inventario.
- **Raccolta vCenter**: gli errori si scrivono. Il questionario prende il totale vero delle macchine, e «Nessuna» si scrive solo se si
  sono viste tutte. Una macchina non letta non è più «0 GB, caso ordinario».
- **Prova su un nodo vero**: i backup falliti si contano su tutti i giri dei 14 giorni (prima solo sugli ultimi 200) e, se l'elenco è
  troncato, il rapporto dice quanti giorni copre. Con la raccolta da un nodo solo non si scrive più «ssh fallito» per nodi mai
  provati, e la rete di migrazione si giudica lo stesso.
- **Questionario**: `id` e `numero` delle righe sono protetti prima di finire in pagina.

## [Non rilasciato] — 2026-12-29 — Anomalie di repository, destinazioni di backup e moduli (raccolta 2.2)

Richiesta di Riccardo. Tre punti dove la configurazione sembra a posto e il guasto si scopre il giorno in cui serve.

- **Repository**: file che apt non legge, versione di Debian sbagliata, sicurezza Debian mancante, Ceph enterprise senza
  sottoscrizione, terze parti, doppioni; elenco dei pacchetti fermo o fallito (con quello «0 aggiornamenti» non vuol dire niente).
- **Destinazioni di backup** (categoria nuova «Backup»): job verso storage inesistente, spento, che non accetta backup o assente su
  un nodo; conservazione mancante; spazio oltre il 75%; esito degli ultimi 14 giorni; verifiche fallite o mai fatte; guest con un
  job ma senza un backup recente.
- **Moduli**: DKMS non compilati per il kernel del prossimo avvio, kernel bloccato, microcode assente, ZFS diverso dai suoi comandi,
  moduli esterni, firmware delle schede diverso fra i nodi.
- **Host singolo**: i job di backup non venivano guardati affatto. Se sono tutti spenti ora è BLOCCANTE.
- **Riavvio pendente**: i kernel si confrontavano come testo, e 6.8.12-10 risultava più vecchio di 6.8.12-9.
- Le raccolte vecchie restano leggibili: un rilievo dice che cosa non è stato controllato.
- **Da provare su un nodo vero prima di pubblicare**: il collector legge comandi nuovi, i formati vengono dai sorgenti di Proxmox.

## [Non rilasciato] — 2026-12-29 — Quello che non si è letto non è quello che manca

- **Una lettura `pvesh` fallita si vede** in «Dati non raccolti», col codice di uscita e il messaggio. Prima spariva, e l'audit
  la leggeva come una lista vuota: un cluster che non rispondeva diventava «Nessun job di backup configurato», BLOCCANTE.
- Se i job di backup non si sono letti il rilievo è ATTENZIONE e dice di guardare a mano. HA, sottoscrizione, repository e
  matcher non letti non danno più rilievi, e nell'inventario c'è «non letto» invece di 0.
- Restano zitte le letture che falliscono di norma: Ceph dove non c'è, regole HA prima di PVE 9, guest agent che non risponde.

## [Non rilasciato] — 2026-12-26 — I dischi in guasto entrano nel rapporto

- **smartctl esce con un codice diverso da zero anche quando ha letto il disco e il disco sta male**: l'audit ne scartava
  l'output come di un comando fallito, e il disco spariva dal rapporto. Ora il testo si tiene; si scarta solo quando il
  disco non si è letto (bit 0 e 1), e allora lo si dice in «Dati non raccolti».
- Un disco senza il testo di smartctl non si salta più: resta il giudizio sulla salute che dà l'API di Proxmox.

## [Non rilasciato] — 2026-09-29 — Le regole dell'audit e del questionario verificate contro il manuale

Richiesta di Riccardo: dopo le rinumerazioni, controllare che le regole con cui audit e questionario giudicano (e autorizzano l'analisi) citino la fonte giusta.
- **345 citazioni** del manuale nell'audit, nell'analisi vCenter, nel portale e nel questionario, estratte con uno script e lette una per una accanto al titolo della sezione citata. Tutte esistono; quasi tutte portano all'argomento giusto. I rimandi a guide e schede nel codice erano già aggiornati.
- **Audit, regola nuova sul limite delle vCPU** (manuale §8.1, §8.7): BLOCCANTE se una VM ha più vCPU (sockets × cores) delle CPU logiche del suo nodo — Proxmox non la avvia; ATTENZIONE se supera il nodo più piccolo, dove l'HA può portarla. Mancava, e il manuale la dà come bloccante. Tre prove, viste fallire.
- **Audit**: il gruppo «Storage» della prontezza alla migrazione citava §11.4.1, che è la rete: ora §4.1. La regola su `pvetest` cita anche §3.2 e dice la conseguenza (VM che non migrano).
- **Questionario**: le quattro domande bloccanti aggiunte il 29/09 non avevano regola, quindi non entravano nell'esito. Ora sì: LUN non vuota o non dedicata (§5.6), console fuori banda (§2.1), sito di DR non deciso e replica ZFS su uno storage che non è ZFS (§4.5). Con casi di prova che le accendono e le spengono.

## [Non rilasciato] — 2026-09-29

### Modifiche

- **Questionario online** (quello che si manda al cliente): aggiunte le voci che la parte A della procedura 01 chiede e che mancavano. Sono la LUN vuota e dedicata con host type Linux DM-MP, lo storage NFS, la console fuori banda dei server, VT-x/VT-d e firmware, gli IP dei worker Veeam, le licenze Windows (KMS, MAK, OEM) e una sezione nuova **8.5 Sito di disaster recovery** (previsto?, dove, collegamento, strumento di replica, IP al failover). Bloccanti ed essenziali: LUN, console, DR previsto, strumento di replica. Traduzioni inglesi comprese; 23 prove del questionario verdi; guardato reso nel browser.
- **I due Word** (ridotto e completo) hanno le stesse voci, e in testa dicono che al cliente si manda quello online: sono la forma stampabile.
- `fonti_manuale.py` rigenerato dopo le correzioni al manuale (Ceph, §11.9.4).


## 2026-09-14 (3) — I profili sanno dei driver VirtIO

Ogni tipologia di carico porta una riga «extra» sui driver VirtIO per
Windows (manuale §11.17): la versione di riferimento, cosa collaudare per
quel profilo, e per i legacy l'ultima versione che contiene il sistema.
Compare nelle descrizioni delle tipologie del portale e nel PDF. Nessuna
regola nuova: è testo di guida, non un rilievo.

## 2026-09-14 (2) — Uno schedule a orari non è un intervallo

Su DTS tre job di replica in perfetto orario risultavano **bloccanti**:
105-0 e 112-0 (schedule `02:00`, ultima sync alle 02:00, prossima alle 02:00
di domani) «22 ore prima contro una cadenza di 120 minuti», 109-0
(`2,22:30`) «2 ore contro 15 minuti». La cadenza veniva dedotta leggendo
`02:00` come «ogni 2 ore» e `2,22:30` come illeggibile → default 15 minuti.

### Correzioni

- **`cadenza_replica` legge il formato calendar-event di PVE** (giorni,
  liste, intervalli, `*/N`): la cadenza è il gap più lungo fra due
  occorrenze consecutive — `02:00` → 24 h, `2,22:30` → 20 h,
  `mon..fri 21:00` → 72 h, `*/2:00` → 2 h. Illeggibile → default PVE.
- **Il ritardo si misura su `next_sync`**, che il nodo dichiara: un job è
  in ritardo se quel momento è passato da più di un ciclo (minimo un'ora),
  non se l'ultima sync è «vecchia» rispetto a una cadenza dedotta. La
  lettura da `last_sync` resta solo dove `next_sync` manca.
- Un job già **in errore** (`fail_count` > 0) non produce anche il rilievo di
  ritardo: è una conseguenza, non un secondo difetto.
- Due prove in `tests/test_parser.py` coi formati veri di DTS, viste fallire
  prima della correzione.

## 2026-09-14 — Le operazioni I/O fallite si leggono, non si gridano

Su DTS il report diceva «Disco scsi0: 2 operazioni I/O fallite dall'avvio»
come **bloccante**, con fonte «blockstat» e nessun rimando: chi leggeva non
sapeva cosa fosse né cosa controllare. Erano 14 scritture rifiutate in 79
giorni su 500 milioni di operazioni, con ZFS sano, kernel senza errori e
SMART a posto.

### Modifiche

- **Severità proporzionata**: bloccante solo con ≥ 50 operazioni fallite o
  una frazione misurabile del totale (≥ 1 su 100.000); altrimenti da
  valutare. Il testo dice quante su quante e in quanti giorni, e cosa
  guardare in ciascun caso.
- **Rimando al manuale**: nuovo **§20.4 «Le operazioni I/O fallite di una
  VM»** (cosa conta QEMU, i due passi di lettura, la tabella dei quadri), e
  la regola lo cita al posto del nome della fonte. Il capitolo dei comandi
  di diagnosi è diventato §20.5.

## 2026-09-10 (7) — Confrontare due verifiche nel tempo

Prerequisito del dossier per cliente: per dire che cosa è stato **chiuso** fra
una verifica e la successiva serve riconoscere lo stesso rilievo in due
raccolte diverse — e un rilievo, finora, era testo.

- **`--rilievi-json`** scrive i rilievi anche come dato, accanto ai due
  documenti. Il Markdown è per le persone; questo serve a confrontare.
- **`confronta(prima, dopo)`** torna **chiusi · rimasti · nuovi**. È la sola
  forma che risponde alla domanda vera — «il lavoro fatto è servito?» — perché
  il conteggio non distingue un problema chiuso da uno sostituito: due
  bloccanti a settembre e due a ottobre possono essere quattro problemi diversi.

### La regola dell'identità, e le due volte che ha sbagliato

**Un numero attaccato a una parola è un NOME; un numero isolato è una MISURA.**

Ci sono voluti due tentativi, e in entrambi i casi l'errore si è visto solo
contando le impronte su una raccolta vera da 212 rilievi:

- azzerando *tutti* i numeri, gli **indirizzi IP** diventavano `N.N.N.N` e due
  rilievi di latenza verso nodi diversi si fondevano — 212 rilievi, 200 impronte;
- tenendo gli indirizzi ma non i nomi di dispositivo, **`scsi0` e `scsi1`**
  della stessa macchina diventavano lo stesso rilievo — 204 impronte, e la
  verifica successiva avrebbe dichiarato «chiuso» un disco mai toccato.

Ora sono 212 su 212. `scsi0`, `net1`, `vlan20`, `bond50` e gli indirizzi
identificano l'oggetto e si tengono; «7,9 ms» e «166 aggiornamenti» sono quello
che si è misurato oggi e si azzerano.

**Il limite, dichiarato**: l'impronta non è a prova di riscrittura. Cambiare il
*testo* di una regola fa risultare chiusi i rilievi vecchi e nuovi quelli
corrispondenti. Chi riscrive un messaggio sta toccando anche lo storico dei
clienti — e dove serve stabilità vera si aggiunge un `codice` esplicito alla
regola, che vince sull'impronta.

## 2026-09-10 (6) — L'assessment di migrazione

- **`strumenti/analizza-vcenter.py`**: dalla raccolta vSphere ai rilievi sulla
  **sorgente** — quello che va sistemato *prima* di importare — e al **metodo di
  migrazione per ogni macchina**, scelto con la tabella del manuale §11.5
  applicata ai dati veri, con il perché dichiarato: «Attach & Move disk — 2595 GB:
  oltre le due migliaia la copia intera è una finestra troppo lunga».
- **Riusa il motore di `audit-nodo.py`** invece di ricopiarlo: livelli, `Esito`,
  tabelle e testo delle regole. Due motori di report divergono, e il giorno che
  divergono i due documenti dello stesso cliente si contraddicono.
- **Le macchine `vCLS-*` non si migrano**: le crea e ricrea vCenter. Restano nel
  grezzo, spariscono dai conteggi e dalle schede.
- **L'estrattore delle fonti scandisce anche questo file.** Una regola che cita
  un paragrafo senza testo estratto rimanda a un documento che il lettore non ha:
  aggiungere un file di regole senza aggiungerlo all'estrattore è il modo in cui
  quella garanzia si perde in silenzio.

Provato su 98 macchine vere di un impianto da 427: **14 bloccanti, 124 da
valutare, 54 informativi**, e tre metodi diversi su tre fasce di dimensione.

## 2026-09-10 (5) — Il collettore vCenter

- **`strumenti/raccogli-vcenter.py`**: raccolta da vSphere in **sola lettura**,
  API REST `/api/`, nessuna dipendenza oltre `requests`. Si lancia dalla
  macchina che ha la credenziale — il file della password non si sposta — e
  scrive un JSON che si porta via.
- **Il campione è per host, non per inventario.** `--campione 30 --host-minimi 3`
  prende le macchine a rotazione fra gli host: le prime N dell'inventario
  stanno quasi sempre sullo stesso host, e le differenze fra host (versione di
  ESXi, datastore, reti) sono metà di quello che serve per una migrazione.
- **Lento di proposito.** Chiamate sequenziali con una pausa: l'API di vSphere
  ha un limite basso di connessioni e superarlo blocca anche i client già in
  corso (§11.5.3).

### Tre cose imparate sul campo, che nessuna documentazione diceva

Collaudato su vCenter 8.0.3 con 427 macchine su 13 host.

- **Una chiamata basta.** `/api/vcenter/vm/<id>` torna la macchina **intera** —
  dischi con capacità e backing, schede con rete e MAC, boot, CPU, memoria.
  Chiedere i pezzi separatamente costava nove chiamate invece di una, e le
  liste dei dischi tornavano per giunta i soli identificativi. Da 287 chiamate
  in 72 s a **117 in 25 s** per lo stesso campione.
- **Gli snapshot non esistono in questa API**: `/api/vcenter/vm/<id>/snapshot`
  risponde 404. Si riconoscono dal nome del file di backing — un disco su
  `NOME-000001.vmdk` gira su un delta — che è poi la cosa che conta per l'import.
- **Le VM spente rispondono 503** su `guest/identity`: non è un errore, è lo
  stato. Si chiede solo alle accese.

## 2026-09-10 (4) — I rilievi che si chiudono con un comando

- **Sezione «Cosa fare — i comandi»** in coda al report: ogni rilievo agibile
  porta il comando esatto che lo chiude, raggruppato per macchina. Su un cluster
  vero sono **72 comandi che chiudono 101 rilievi su 212**: il report smette di
  essere un elenco di cose che non vanno e diventa una lista di cose da fare.
- **Non tutti i rilievi ce l'hanno, ed è voluto.** «VLAN 20 ha reti diverse fra
  i nodi» non ha un comando: ha una decisione. Dove il comando non esiste non se
  ne inventa uno approssimativo.
- **Nessun comando viene eseguito.** Lo strumento resta in sola lettura — è la
  proprietà che lo rende accettabile sull'impianto di un cliente, e non si spende
  per comodità.

### Il rischio vero, e le tre guardie che lo tengono

Il pericolo non è sbagliare un comando: è emetterne **due che si disfano a
vicenda**, perché `qm set` riscrive l'intero valore invece di modificarlo.

- **Un disco, un comando.** `discard` e `iothread` mancanti sullo stesso disco
  producono una riga sola con entrambi: separati, il secondo cancellava il primo.
- **Un parametro, un comando.** Se due regole toccano lo stesso parametro della
  stessa macchina ne sopravvive uno.
- **A parità di gravità vince la regola di profilo**, che sa che cosa fa la
  macchina: su un firewall il manuale vuole `--cpu host`, non
  `x86-64-v2-AES` — e senza questo criterio vinceva la generica solo perché
  viene valutata prima.

Tutte e tre hanno una prova che le tiene ferme.

## 2026-09-10 (3) — Le regole che guardano il cluster, non la singola macchina

Trentacinque regole nuove in dieci famiglie, dal catalogo in
`docs/superpowers/specs/2026-09-10-regole-deterministiche-design.md`. Il criterio
è uno solo: **una regola è deterministica solo se esiste un campo raccolto che la
decide**, e ogni regola nomina il proprio campo.

- **Categoria nuova «Coerenza del cluster»**, in testa al report. Ci finiscono i
  rilievi che nascono dal *confronto* fra nodi — una VLAN con reti diverse, un
  MTU divergente, kernel o repository disallineati — perché non appartengono a
  nessun nodo: sotto «Nodo PX-03» chi legge non li collega agli altri due. Ogni
  rilievo mostra **i valori a confronto**, non solo l'anomalia.
- **Reti di servizio**: dice quando corosync e lo storage passano sullo stesso
  rame, e quando un guest è attestato sulla VLAN del cluster.
- **Rete di migrazione**: se non è dichiarata, la migrazione a caldo viaggia
  sulla rete di corosync — ed è il rilievo più grave del lotto, perché non c'è
  niente di rotto da guardare finché non si migra una macchina grossa.
- **Replica e HA**: guest replicati che nessuno accende, nessuna regola HA,
  job in errore o in ritardo.
- **Firewall a due interruttori** (§15.3): acceso al datacenter e spento sugli
  host, le regole non filtrano niente e `pve-firewall status` dice comunque
  «enabled/running». Più il controllo anti-lockout prima di suggerire di
  accendere.
- **Ceph**: pool con meno di tre copie o `min_size 1`, monitor in numero pari,
  flag `noout` lasciato acceso dopo una manutenzione, OSD sbilanciati.
- **Storage e notifiche**: dischi su storage locale in un cluster, backup che
  scrivono su un nodo solo, nessun matcher che instradi gli avvisi.

Cinque chiamate in più in raccolta (firewall, definizioni storage, pool e OSD
Ceph, notifiche), tutte in sola lettura. Le regole **tacciono** sulle raccolte
fatte prima che quelle chiamate esistessero: l'assenza del dato non è un difetto
del cliente.

### Due difetti trovati scrivendo, che valgono oltre questo lotto

- **Un'età si misura dall'istante della RACCOLTA, non da adesso.** Rianalizzando
  un JSON di tre ore prima, sette job di replica in orario risultavano in ritardo
  di tre ore. Ora l'istante viaggia col dato (`raccolto_il`), e senza di esso la
  regola tace invece di mentire.
- **Quel timbro va messo dove si raccoglie**, non nel flusso comune: messo lì,
  scriveva «adesso» anche su un JSON letto da disco — cioè esattamente l'errore
  che il campo esiste per evitare.

## 2026-09-10 (2) — I rilievi guardano le macchine accese

- **I rilievi si fanno sulle VM accese**; l'inventario continua a elencarle
  tutte, con il loro stato. Una macchina spenta non ha un carico da confrontare
  con la propria tipologia, e su un cluster con nove template fermi il report
  si riempiva di scostamenti che nessuno avrebbe agito. Il filtro è il campo
  **Stato** che dà Proxmox, non una deduzione.
- **`--con-spente`** rimette anche le spente fra i rilievi. Da non confondere
  con `--solo-accese`, che agisce alla raccolta: quelle VM non vengono proprio
  interrogate e il dato grezzo non le contiene, quindi non si può cambiare idea
  dopo.
- L'intestazione dei due documenti dichiara **su cosa si è lavorato** («i 25
  accesi, 14 spente escluse»): un report che tace su cosa ha escluso mente per
  omissione.
- Se lo stato **manca** — nodo che non ha risposto — la VM resta nei rilievi:
  meglio un rilievo di troppo che una macchina sparita in silenzio.

## 2026-09-10 — L'invio al portale dice per chi si sta raccogliendo

- `--invia` accompagna la raccolta con il **nome e il codice del cliente** già
  dichiarati a `--cliente` e `--codice`. Prima non viaggiavano: con il codice
  universale la verifica arrivava anonima, e i documenti che il portale genera
  uscivano intestati «cliente» pur avendo noi il nome sotto mano. Il portale li
  usa solo dove il codice non ha già un cliente suo.
- Le intestazioni HTTP sono ASCII, quindi il nome si cifra in percentuale:
  «IT&M» e i nomi con accenti arrivano interi.

## 2026-09-07 (10)

### Il questionario giudica le risposte, non solo la loro presenza — e nasce il livello «Essenziale»

Richiesta: «servirebbe una versione del questionario con i dati assolutamente fondamentali da richiedere e i parametri che sarebbero bloccanti nella migrazione».

Il questionario aveva già 37 campi marcati **BLOCCANTE**, ma «bloccante» voleva dire soltanto *«questa domanda va risposta»*: `storage_unmap = No` e `storage_unmap = Sì` valevano uguale — barra al 100%, esportazione permessa, e il blocco lo scopriva chi leggeva il Markdown, se lo notava. Mancavano due cose diverse fra loro: una vista più corta, e un giudizio su *come* si è risposto.

- **Tre livelli al posto di due**: `Essenziale · Base · Completo`, annidati. L'essenziale sono **57 domande** e quattro tabelle ridotte alle colonne indispensabili (VM: nome, SO, vCPU, RAM, disco, firmware — nodi: modello, CPU, core, RAM, NIC — IP: management e i due anelli corosync — VLAN: id, uso, subnet), contro le 84 della base e le 120 della completa. Base e Completo mostrano **esattamente** quello che mostravano prima: si è aggiunto un gradino sotto, non spostato quelli esistenti. Si comincia dal minimo col cliente e si allarga senza ribattere niente, perché è la stessa pagina e la stessa bozza
- **Il perimetro dell'essenziale sta in un elenco solo** (`ESSENZIALE`, in cima al modello dati) e non sparso dentro le 121 definizioni: è una scelta che si deve poter leggere e discutere tutta insieme
- **Trenta regole di blocco** (`REGOLE_BLOCCO`) valutano le risposte e producono un **Esito**: quanti blocchi, quanti «da verificare», cosa comporta ciascuno e cosa serve per toglierlo di mezzo. Vale per vSAN, nomi di datastore con caratteri speciali, cifratura via Storage Policy, credenziali sui singoli ESXi, nessun host liberabile, nessuno spazio per il rollback, BitLocker senza recovery key, RDM, cluster applicativi, licenze legate all'hardware, thin provisioning, UNMAP, ZFS su RAID hardware, RPO zero su ZFS locale, capacità richiesta oltre lo spazio libero, SAS con meno porte che nodi, due nodi senza QDevice, una sola NIC per nodo, repository irraggiungibili, Veeam senza storage file-level
- L'esito compare **in cima al documento**, come conteggio nella colonna di sinistra, e **in testa all'export Markdown** — che è la parte che arriva al cliente e al collega. I «da verificare» stanno in un riquadro che si apre a richiesta: con dieci rilievi aperti il questionario finiva sotto la piega
- **Le regole guardano sempre tutte le risposte**, anche quelle di domande nascoste dal filtro attivo: un blocco che sparisce cambiando vista sarebbe una bugia. E **non impediscono l'esportazione**: un blocco aperto è un'informazione da consegnare, non un errore da nascondere. Resta invece il blocco sui campi bloccanti lasciati *vuoti*, che è un'altra cosa — lì manca il dato
- **Il questionario entra nel cancello.** Aveva 121 campi e nessun test: `tests/test_questionario.mjs` carica la pagina in un DOM finto (node, già presente sul Mac) e verifica che ogni id citata esista davvero, che i tre livelli siano annidati, che ogni regola punti a un campo reale, che ogni testo abbia la traduzione inglese, e che ciascuna delle trenta regole si accenda e si spenga sulle risposte attese — 62 casi che si leggono come la specifica di cosa il questionario considera bloccante. `scripts/controlla.sh` lo esegue, e lo salta se node non c'è

**Perché serviva il test**: una regola che punta a un campo inesistente non si accende mai e non lo dice a nessuno; una id sbagliata nell'elenco dell'essenziale toglie una domanda dalla vista minima senza un errore. Sono esattamente i guasti silenziosi che il resto del repo previene con `controlla.sh`, e che qui non erano coperti.

**Provato**: 14 test verdi, cancello verde, e la pagina renderizzata in Chrome headless nei tre livelli, in italiano e in inglese, con un cliente di prova che accende otto blocchi e sei verifiche.

## 2026-09-07 (11)

### Le regole del questionario mostrano il manuale, non lo citano soltanto

Richiesta: «le regole devono mostrare il manuale». È la stessa scelta fatta il 2026-09-04 per il report dell'audit — un rimando a un documento che il lettore non ha non ha spiegato niente — applicata alle trenta regole di blocco.

- **Ogni regola dichiara la sua fonte** (`fonte:"§…"`): venti ancore distinte nel manuale operativo Proxmox VE di Domarc. La Parte 11 (*Migrare da VMware vSphere*) copre l'assessment per VM e le trappole note; la Parte 1 i vincoli di progetto, le reti, il conto degli snapshot su LVM e il vincolo Veeam; §3.5 il QDevice, §4.2 e §4.5 ZFS, §5.2 e §5.8 il SAS e il dimensionamento, §8.1 il tipo di CPU, §12.12 il dump dei database
- **`strumenti/estrai-fonti.py` ora serve anche il questionario**: legge le ancore dalle regole, estrae i passaggi dal manuale e li scrive **dentro l'HTML**, fra due marcatori. Il questionario è una pagina autonoma che gira offline dal computer del tecnico: il testo deve stare lì dentro, non in un file accanto
- **Nell'esito** ogni rilievo porta il rimando (`manuale §1.7 › 1.7.1 Il vincolo Veeam, per esteso`) che è un collegamento; **in coda al documento** la sezione **«Le regole applicate»** riporta ogni passaggio richiamato con il testo per esteso e la sua origine (`manuale/01-progettare.md:150 · Parte 1 · Manuale operativo Proxmox VE — Domarc 1.0 · verificato il 2026-09-01`). Un'affermazione tecnica senza provenienza, fra un anno, è indistinguibile da una sbagliata
- **Ogni passaggio compare una volta sola**, anche se lo citano più regole: §11.2.1 è la fonte di cinque rilievi, ripeterlo cinque volte renderebbe illeggibile il documento. Compaiono solo le regole che le risposte hanno richiamato — il criterio del report dell'audit
- **Un renderer minimo traduce il Markdown del manuale in HTML** (tabelle, blocchi di codice, citazioni, elenchi, grassetto, codice inline): §11.13 «Trappole note» è una tabella di venti righe, e senza sarebbe una colata di pipe
- **Il blocco generato non si modifica a mano**, come `fonti_manuale.py`: `--verifica` confronta l'HTML con quello che il manuale produrrebbe oggi e fallisce se qualcuno l'ha toccato o se il manuale è cambiato sotto. Provato manomettendo un passaggio e inventando una citazione: entrambe le guardie scattano
- **`[INTERNO]` non esce**, come per l'audit: il questionario è pubblicato su GitHub Pages, e un test lo verifica sull'intera pagina

**Una trappola trovata scrivendo**: il regex che estrae le ancore dal sorgente dell'audit si ferma sull'apostrofo, perché non sa distinguerlo dalla virgoletta che chiude la stringa — `§11.5 › 11.5.1 Regole per l'import wizard` sarebbe stata tagliata a `§11.5 › 11.5.1 Regole per l`. Invece di toccare quel regex (condiviso con l'audit e fissato da un test) il questionario ne ha uno suo, agganciato al campo `fonte:"…"` fra virgolette doppie: legge l'ancora intera, e le due copie restano indipendenti.

**Provato**: cancello verde; 23 test del questionario, nove nuovi (ogni regola cita il manuale e la citazione ha il suo testo · ogni fonte porta la sua origine · niente `[INTERNO]` nella pagina · il renderer regge la tabella di §11.13 · un passaggio citato da più regole compare una volta · le regole finiscono nel Markdown col testo e con l'origine). Pagina renderizzata in Chrome headless: 152 → 183 KB, sempre un file solo, sempre offline.

## 2026-09-04 (9)

### Il report riporta la regola, non solo il suo numero

Richiesta: «sarebbe estremamente utile che nel report si recuperasse non solo il riferimento al manuale, ma proprio l'articolo, per giustificare quel consiglio, in modo da non dover recuperare il manuale».

- **`strumenti/estrai-fonti.py`** legge il manuale operativo Proxmox VE di Domarc (repo DA-Proxmox-Docs) ed estrae **solo i passaggi che un rilievo cita**, scrivendoli in `fonti_manuale.py`. Non si copia il manuale intero: è il documento di Domarc, vive nel suo repository, e una copia integrale in un repo pubblico fra sei mesi lo contraddirebbe
- Il file dei rilievi guadagna in fondo **«Le regole applicate»**: per ogni regola citata, il testo per esteso con file e riga di origine, e l'edizione del manuale da cui viene. Compaiono solo le regole che quel report cita davvero
- **I blocchi `[INTERNO]` del manuale non escono mai**: il paragrafo che li contiene viene scartato in estrazione, e due test lo verificano — questo repository è pubblico
- **Le citazioni ora sono ancore verificabili**, non testo libero: `manuale §8.3 › Cache mode` punta a sezione e sottosezione reali. Il cancello fallisce se una citazione non risolve, e se il manuale cambia sotto (`--verifica`, saltata sulle macchine che il manuale non ce l'hanno)

**Tre citazioni erano sbagliate, e se ne è accorta l'estrazione**: il fleecing citava §12.7, che è «Prune, garbage collection e verify» — è §12.6. Le regole di rete citavano la Parte 5, che nel manuale è lo storage a blocchi: la regola sugli anelli corosync sta in §1.3, la configurazione di rete del nodo in §2.6. E i certificati citavano la Parte 13 (accessi e permessi) invece di §2.7. Erano rimaste dalla vecchia numerazione della guida-carico, assorbita nel manuale come Parti 8 e 9: finché la citazione era una stringa libera nessuno poteva accorgersene.

**Provata su tutto**: il report del cluster di prova cita 38 regole e le riporta tutte; quello del nodo singolo 21. Una prova verifica che il testo di una regola citata finisca davvero nel report, e che una regola non citata non ci finisca.

## 2026-09-04 (8)

### Sette tipologie di VM invece di tredici, e una proposta automatica dal nome

Richiesta: "vorrei semplificare le tipologie". Le 13 di prima erano la trascrizione uno a uno dei paragrafi della guida-carico, e diverse condividevano le stesse regole.

- **Sette tipologie**, raggruppate per regole uguali: 1 domain controller/DNS · 2 database · 3 applicativo/web/monitoraggio · 4 rete (firewall, proxy, load balancer) · 5 dati (file server, log/SIEM, backup server) · 6 terminal server/VDI · 7 test/legacy/replica. Dove due profili uniti differivano in un dettaglio, il dettaglio resta come nota informativa, non come rilievo
- **Proposta automatica** dal nome della VM e dal sistema operativo visto dall'agent (`INDIZI_PROFILO`): la tabella la mostra con un asterisco, INVIO accetta tutte le proposte, un VMID la cambia, `t` chiede una per una con la proposta come default. Senza terminale vale la proposta. Sul cluster di prova (54 VM) propone 42 tipologie e nessuna sbagliata; le 12 senza indizio restano non classificate — meglio nessuna proposta che una errata
- **I file di profili già salvati si convertono da soli** (13 → 7, tabella `CONVERSIONE_PROFILI_V1`); il file porta ora `"_versione": "2"`
- Il file dei profili di un nodo singolo prende il nome dall'hostname, non dall'indirizzo con cui ci si collega (prima `root@ip` e `ip` davano due file diversi)
- Bug trovato provando: le VM salvate come "non classificata" non ricevevano la proposta al giro successivo

## 2026-09-04 (7)

### Nasce il repository: `audit-nodo.py` esce dal manuale Proxmox

Lo script è cresciuto per due giorni dentro `manuali/proxmox/tool/` (repo `DA-Proxmox-Docs`), accanto al manuale di cui applica le regole. È diventato un programma di 2.000 righe con un proprio ciclo di vita: da oggi ha un repository suo, `DA-Proxcheck`, creato con `bin/nuovo-progetto` secondo lo standard di `~/Progetti`. Nel manuale resta il rimando (Appendice A.17-bis) e la storia qui sotto, copiata dal CHANGELOG del manuale perché è la storia di questo programma.

- Aggiunti `tests/test_parser.py` (i parser dei formati verificati su nodi reali — SMART ATA/NVMe, `corosync-cfgtool`, `pveperf`, nomi dei file — così una regressione fa fallire `scripts/controlla.sh`, non il tecnico dal cliente)
- I report generati (`*_inventory.md`, `*_report.md`, `*.json`) sono git-ignored: contengono dati di infrastrutture di clienti

---

## Storia precedente (dentro `DA-Proxmox-Docs`, `tool/audit-nodo.py`)

## 2026-09-04 (6)

### `audit-nodo.py`: due file separati (inventario e rilievi), nome e codice cliente nel nome dei file

Richiesta: "il report spezzato in due parti, una di inventario e una di rilevamenti; deve essere richiesto il nome del cliente e possibilmente il codice, per generare i file col nome corretto: codcli_nomecli_IP_inventory o report".

- **Due Markdown** al posto di uno: `<codcli>_<cliente>_<ip>_inventory.md` con cluster, nodi, hardware, storage, rete, performance, VM e container — solo dati, nessun giudizio — e `<codcli>_<cliente>_<ip>_report.md` con riepilogo esecutivo, legenda dei livelli, rilievi su cluster/nodi/hardware/storage/rete/performance, e una scheda per VM con i soli rilievi e il profilo assegnato. Separati perché hanno lettori diversi: l'inventario lo si allega a un'offerta o a un passaggio di consegne, i rilievi sono la lista di lavoro
- **Cliente**: `--cliente` e `--codice` da riga di comando, campi per host nel menu (salvati in `hosts.json`, insieme all'etichetta), oppure chiesti all'avvio se mancano e c'è un terminale. Senza terminale e senza argomenti si usa il nome del cluster
- `--output` ora è la **cartella** dei due file (default: quella corrente); i nomi li compone lo script. Nel nome l'indirizzo tiene i punti, il resto va a trattini; il codice si omette se non c'è

**Verificato** rianalizzando i JSON dei due cluster: `D001_Domarc-Srl_<ip>_inventory.md` (55 kB, zero rilievi dentro) e `_report.md` (38 kB); con un terminale, le domande "Nome cliente" e "Codice cliente" precedono la raccolta.

## 2026-09-04 (5)

### `audit-nodo.py` 2.0: tutto il cluster con una connessione, collector remoto, performance, report completo

Riscrittura dell'architettura, su richiesta: "dell'host viene riportato pochissimo così come delle VM", "verifica anche le caratteristiche del cluster e del corosync", "se il sistema fa parte di un cluster indaga tutti i nodi e tutte le vm", "deve essere eseguito da un client osx, linux o windows".

**Architettura nuova.** Prima: decine di comandi SSH separati, uno per dato, dal Mac. Ora: un **collector** Python (solo stdlib) viene inviato al nodo d'ingresso e gira **una volta**; interroga l'API locale (`pvesh … --output-format json`, che è la fonte più ricca e stabile) e pochi comandi di sola lettura, e restituisce un unico JSON. Se il nodo è in cluster, il collector ripete la raccolta sugli **altri nodi via l'SSH interno del cluster** (le chiavi che Proxmox distribuisce da sé per migrazioni e `pvecm`): dal client parte **una sola connessione**, una sola password. Nessun file resta sui nodi.

- Conseguenza per i **client Windows**: senza `ControlMaster` (che l'OpenSSH di Windows non ha) una connessione sola è l'unico modo per non chiedere la password a ogni comando. Aggiunti anche: console forzata a UTF-8 (i simboli 🔴🟡 su `cp1252` facevano crashare `print`), abilitazione dei colori ANSI via `SetConsoleMode`, niente `accept-new` dove l'OpenSSH è troppo vecchio per conoscerlo
- **Cosa si raccoglie in più** (tutto verificato sugli endpoint reali di PVE 9.2): stato nodo con boot/secure boot/KSM, sottoscrizione e repository, aggiornamenti pendenti e kernel installato vs in esecuzione, servizi, certificati, rrddata dell'ultima ora (CPU, iowait, PSI, swap, ARC), dischi con `wearout` dell'API + SMART, topologia di rete (`ip link`, `/proc/net/bonding`), corosync.conf + `pvecm status` + `corosync-cfgtool -s`, **ping fra gli anelli** di tutti i nodi, job di backup e guest scoperti, HA, replica, Ceph, SDN; per VM: config, stato runtime con `blockstat` (latenze di scrittura e flush dall'avvio), snapshot, modifiche pendenti, rrddata, e via guest agent SO, filesystem, IP e orologio; container LXC
- **Controlli nuovi**: quorum e voti, due nodi senza QDevice (bloccante), numero pari senza QDevice, anelli sulle stesse NIC fisiche o stessa subnet, latenza > 2/5 ms, perdita pacchetti, nodi online ma non raccolti; repository enterprise senza sottoscrizione (bloccante: il nodo non si aggiorna), riavvio pendente, certificati in scadenza, RAM > 90 %, swap > 25 %, overcommit vCPU e RAM, storage inattivo, ZFS > 80 % e `zpool status -x` (bloccante se c'è corruzione), bond degradato o **con un solo slave**; snapshot > 30 giorni, agent che non risponde, filesystem del guest > 90 %, orologio del guest, latenza flush > 20 ms, I/O falliti, machine 11.0 senza pve2 su Windows/Intel; container privilegiati
- **`--performance`**: `pveperf` su `/` e sui primi due storage locali (fsync/s con soglie indicative <200 / 200-1000 / >1000, DNS interno > 500 ms → attenzione). Opzionale perché scrive un file temporaneo per il test fsync; è l'unica cosa che non è pura lettura
- **Report Markdown** rifatto: riepilogo esecutivo con tabella per categoria e "da risolvere prima di tutto", cluster (nodi, anelli per nodo con NIC fisiche, latenze, HA, job di backup), una sezione per nodo (stato, storage, ZFS, LVM-thin, rete, bond, hardware con usura e ore, performance, pveperf), inventario VM a 22 colonne con nodo, tabella performance delle VM accese, scheda per VM (dischi, filesystem del guest, IP, rilievi), container, rilievi per categoria, dati non raccolti
- **UI**: colori (spenti con `--no-color` o senza tty), avanzamento nodo per nodo su stderr, `--breve`, `--json` per i dati grezzi e `--da-json` per rianalizzarli senza riconnettersi, `--solo-questo-nodo` per non estendere al cluster; nel menu voci "solo questo nodo" e "performance", e l'esito dell'ultimo audit accanto a ogni host
- I profili VM si salvano **per cluster** (`profili-<cluster>.json`), perché i VMID sono unici nel cluster e le VM migrano fra nodi

**Bug trovati provando su infrastruttura vera**, non a occhio: il guest agent restituisce `{"error": …}` invece di una lista quando un comando non è supportato (MikroTik CHR) e il parser lo prendeva per un elenco; `pveperf` su ZFS non misura letture e seek e mostravo 0 invece di "non misurato"; uno scarto di orologio di esattamente +2 h è l'agent che riporta l'ora locale, non un orologio rotto — ora è informativo; le interfacce `tap` dei guest finivano fra le "NIC fisiche" di un anello quando il bridge ha porte guest; senza `--host` lo script eseguiva il collector sul Mac invece di aprire il menu.

**Verificato**: cluster di prova, 4 nodi e 54 VM, con `--performance`, in 5 minuti e una sola connessione — tutti e quattro i nodi raccolti via SSH interno. Ha trovato due bloccanti veri: su un nodo lo slave `nic3` di `bond10` è DOWN e `zpool status` riporta corruzione dati sul pool `zfs`; più swap al 100 % su un nodo e DNS interno a 1 s su tutti i nodi. il nodo singolo singolo (20 VM, 1 CT) in 2 minuti. Menu e tabella interattiva provati con uno pseudo-terminale. Il terzo cluster (<terzo-cluster>) non è raggiungibile da questa rete.

## 2026-09-04 (4)

### `audit-nodo.py`: le classificazioni VM si salvano da sole, per host

Su richiesta esplicita: "i parametri della scansione devono essere salvati per ripeterli, non la password, ma la tipologia di VM e l'IP sì".

- **`~/.config/audit-nodo/profili-<host>.json`**, uno per host, scritto automaticamente dopo ogni scansione interattiva — nessun bisogno di ricordarsi `--salva-profili`. Ripetere una scansione sullo stesso host mostra subito, in tabella, le VM già classificate: si preme INVIO e si procede, senza rispondere di nuovo alle stesse domande
- **L'IP/host** era già salvato dal menu (`hosts.json`); resta l'unica altra cosa persistita
- **La password non è mai stata salvata, e resta così**: verificato che l'unico contenuto scritto su disco sia `{vmid: profilo}` — l'autenticazione passa sempre direttamente al processo `ssh`, mai per una variabile di questo script
- `--profili`/`--salva-profili` restano per un percorso esplicito quando serve (es. condividere un file tra colleghi); senza, si usa il percorso automatico
- Il menu riconosce da solo il file automatico: la voce "Vedi/modifica i profili VM già assegnati" ora compare anche senza aver configurato a mano il campo "File profili"

**Verificato con un vero pseudo-terminale su due giri consecutivi**: primo giro, classificazione di una VM e salvataggio automatico confermato a video; secondo giro sullo stesso host, messaggio "Profili già noti" e la VM già mostrata in tabella con il suo profilo, INVIO diretto ai controlli senza richieste aggiuntive.

## 2026-09-04 (3)

### `audit-nodo.py`: inventario completo in Markdown, hardware da Proxreporter, controlli VM estesi

Tre richieste, affrontate insieme perché si toccano: l'inventario in Markdown doveva includere anche l'hardware, e i controlli VM "il più possibile" dovevano coprire cose che l'audit non guardava ancora.

**Dati di acquisizione presi da Proxreporter** (il tool di reporting Domarc, 19.037 righe, già in produzione), su indicazione esplicita: solo la parte di **lettura** (`hardware_monitor.py`), niente di quanto in Proxreporter esiste per inviare allarmi, email o report a Domarc — questo script resta un lettore locale via SSH, non un agente.

- **SMART su tutti i dischi fisici**: salute complessiva, settori riallocati, settori pending, settori non correggibili, temperatura. Filtrati automaticamente gli `zd*` (zvol ZFS, i dischi virtuali delle VM: comparivano nello stesso elenco dei dischi fisici e `smartctl` su di loro non ha senso)
- **Parser SMART separato per NVMe**: il formato `smartctl -A` di un NVMe (chiave: valore — Critical Warning, Percentage Used, Media and Data Integrity Errors) non ha nulla in comune con la tabella di attributi numerati di un disco ATA/SATA che Proxreporter già interpreta. Un parser scritto solo per l'uno, sull'altro, non troverebbe nulla — e infatti non lo trovava, finché non ho verificato l'output reale di un NVMe
- **Memoria ECC** (sysfs, `edac-util` non è presente sui nodi reali verificati) e **RAID mdadm** (`/proc/mdstat`)

**Due bug trovati per caso mentre verificavo i risultati su infrastruttura reale, non nel codice a occhio:**

1. **Falso bloccante sistematico su ogni disco SATA/SAS**: il controllo di salute cercava la sottostringa `"FAILED" in output`, ma la tabella attributi ATA ha un'intestazione di colonna `WHEN_FAILED` che **contiene** letteralmente "FAILED" — su ogni disco, sano o no. Il codice originale di Proxreporter evita il problema con l'ordine if/elif (`PASSED` controllato per primo); nel portare la logica avevo invertito quell'ordine. Risultato: due dischi perfettamente sani (`smartctl -H` diceva PASSED) segnalati come guasto imminente. Corretto ancorando il controllo alla frase esatta di smartctl, non a una sottostringa
2. **Soglia di temperatura sbagliata per genere di disco**: le soglie 45°C/55°C di Proxreporter, tarate sul suo parco di dischi SATA, segnalavano bloccante un NVMe a 65°C — verificato che il firmware del disco stesso riportava `Critical Warning: 0x00` e non aveva mai superato la propria soglia critica. Un NVMe lavora normalmente più caldo di uno SATA. Corretto: su NVMe la temperatura resta solo informativa, il segnale autorevole è il bit Critical Warning (già controllato)

**Controlli VM estesi** (§1.1-1.4 della guida-carico, non ancora coperti):
- `scsihw` deve essere `virtio-scsi-single` quando la VM usa bus SCSI — **trovate 3 VM reali** con `virtio-scsi-pci` sul cluster di prova
- Bus SATA/IDE su un disco dati (non un lettore CD vuoto o cloudinit) segnalato, salvo intento dichiaratamente legacy
- **Multiqueue non più solo una nota di testo**: per i profili che lo richiedono su tutte le interfacce senza condizioni (Appliance di rete, Proxy), ora si verifica davvero che ogni interfaccia abbia `queues` impostato e pari alle vCPU

**Inventario in Markdown** (`--output`), sia dell'host che delle VM, non solo i rilievi: CPU, storage, pool ZFS, LVM-thin, dischi fisici, bond, corosync, orologio, firewall per il nodo; profilo, vCPU, CPU type, RAM, balloon, scsihw, numero dischi, rete (con eventuale multiqueue), agent, protection, onboot per ogni VM.

**Verificato su due cluster indipendenti dopo ogni correzione**, non solo sul primo che ha rivelato il problema.

## 2026-09-04 (2)

### `audit-nodo.py`: tabella di tutte le VM dopo la scansione, assegnazione manuale del profilo

Il ciclo precedente chiedeva il profilo VM per VM, senza vista d'insieme. Ora, da un terminale vero, dopo la scansione compare **prima una tabella con tutte le VM trovate** — VMID, nome, vCPU, RAM, disco, rete, e il profilo assegnato finora — e si sceglie un VMID per classificarlo (o correggerlo), `t` per farle tutte in sequenza, o INVIO per procedere. La tabella si aggiorna a ogni assegnazione, così si vede subito cosa manca.

L'uso non interattivo (`--profili`, da script o cron) resta invariato: nessun prompt si accende quando non c'è un terminale a guardarlo.

**Un bug vero, trovato per caso mentre verificavo la nuova colonna "Rete" della tabella**: `parse_reti()` non aveva mai valorizzato il campo `modello` da quando è stato scritto. Il formato reale di `netN` è `virtio=MAC,bridge=...` — il modello è la *chiave* del primo campo, non un valore isolato senza `=` come la funzione assumeva. Il controllo "scheda di rete non-VirtIO" in `controlla_generali()` non è **mai** scattato, su nessun cluster, da quando esiste. Corretto riconoscendo il primo campo dal fatto che il suo valore è un MAC address. Verificato subito dopo sul cluster di prova: **due VM Windows con `vmxnet3` e una con `e1000e`** — tre schede di rete non-VirtIO reali, mai segnalate finora.

**Verificato con un vero pseudo-terminale**, non solo a occhio sul codice: le prime prove con input simulato via pipe fallivano perché senza un terminale vero `sys.stdin.isatty()` restituisce `False`, e il ramo interattivo non si attivava affatto — poi, con uno pseudo-terminale reale (`pty`), un primo harness basato sui tempi di attesa ha inviato l'input troppo presto (durante la connessione SSH); il test finale attende il testo esatto del prompt prima di rispondere. Con quel test: tabella iniziale corretta, assegnazione di VM 107 a "Domain Controller" riflessa subito nella tabella, sezione "VM — profilo di carico" popolata nel resoconto finale, file `--salva-profili` scritto correttamente.

## 2026-09-04

### `audit-nodo.py`: default a root con password, e controlli estesi su storage/rete

Due richieste dopo un tentativo reale fallito (host senza `root@`, respinto in `BatchMode`).

**Connessione SSH ripensata:**
- **Default automatico a `root`** se l'indirizzo non specifica un utente — risolve esattamente il caso che era appena fallito, invece di limitarsi a spiegarlo meglio
- **Autenticazione a password come fallback**, non solo a chiave: la connessione iniziale non usa più `BatchMode=yes`, quindi SSH può chiedere la password sul terminale vero quando la chiave non basta
- **Una sola autenticazione per tutto l'audit**, non una per comando: la connessione iniziale è multiplexata (`ControlMaster`/`ControlPath`/`ControlPersist`), e le decine di comandi successivi (uno per VM, uno per disco, uno per storage...) la riusano senza richiedere nulla

**Un bug trovato durante la verifica**: il percorso del socket di controllo superava il limite di ~104 caratteri di un socket Unix su macOS (`tempfile.gettempdir()` è lunghissimo lì, e il token `%C` di ssh aggiunge un hash intero) — ssh falliva con *"too long for Unix domain socket"* invece di connettersi. Corretto con un percorso fisso e corto (`/tmp/audit-nodo-ssh/cm<pid>`).

**Controlli nuovi**, tutti verificati sul formato reale dei comandi prima di scrivere il parser (stessa disciplina delle volte scorse, dopo i tre bug di parsing già trovati):
- **LVM-thin**: il metadato del pool, che si esaurisce indipendentemente dallo spazio dati e rende il pool di sola lettura quando succede — un limite separato da sorvegliare separatamente (manuale Appendice A.8)
- **Orologio**: `System clock synchronized` — bloccante se `no`, coerente con quanto già scritto in `manuale/02-installare.md` su un disallineamento che rompe il cluster in modi difficili da leggere
- **Bond e firewall PVE**: riportati come informazione, non come rilievo — il manuale non prescrive una modalità di bond o uno stato del firewall giusti in assoluto, dipendono dal disegno di rete del cliente. Dove non c'è una soglia da citare, lo script non ne inventa una

**Il resoconto ora è organizzato per categoria** (Cluster/quorum, Storage, Rete, VM) invece che come elenco piatto: una tabella di riepilogo in cima, poi il dettaglio raggruppato. La categoria si deriva dall'ambito del rilievo in un solo punto (`categoria_di()`), non è un parametro in più da passare nei ~30 punti che generano un rilievo.

**Verificato su due cluster indipendenti** dopo ogni modifica: la connessione multiplexata confermata attiva a processo (`ps aux` mostra il master `ControlMaster` e i comandi figli che vi si agganciano via `ControlPath`); i nuovi controlli silenziosi su nodi sani, nessun falso positivo.

## 2026-09-03 (5)

### `audit-nodo.py`: menu interattivo con elenco host salvati

Su richiesta: uno script che chiede tutti i parametri a memoria (`--host`, `--solo-accese`, `--profili`...) non è comodo da usare tutti i giorni su clienti diversi. Aggiunto un menu, senza dipendenze in più:

- **Nessun argomento, da un terminale vero** apre il menu (`--menu` lo forza sempre, anche insieme ad altri flag — utile per gli script di test). Con qualunque flag esplicito il comportamento a riga di comando resta quello di sempre, invariato: niente si accende di sorpresa in uno script o in un cron
- **Elenco host**: indirizzo SSH, etichetta, e i parametri già associati (solo VM accese, solo nodo, file profili, output) in un colpo d'occhio — aggiungere, modificare, rimuovere
- **Menu parametri per host**: ogni valore si vede e si cambia con un numero; `s` salva, `a` lancia l'audit con quei parametri sul momento
- **Profili VM salvati**: se un host ha un file `--profili`, una voce in più li elenca (VM → tipologia) e permette di correggerne uno senza rifare l'intervista da capo
- **L'elenco vive solo in locale**, in `~/.config/audit-nodo/hosts.json` — mai nel repository, stesso principio delle credenziali clienti nel vault

**Verificato con un giro completo end-to-end**: creazione host da menu, modifica di un parametro, salvataggio, lancio reale via `a` contro il cluster di prova (rispettando `--solo-accese` salvato: 10 VM, non 13), fino all'uscita pulita.

**Un difetto di robustezza corretto durante quella stessa verifica**: un EOF imprevisto sullo stdin (terminale chiuso, Ctrl-D, o — nel test — input che finiva prima del previsto) mandava lo script in traceback invece di uscire con un messaggio. `EOFError`/`KeyboardInterrupt` ora si intercettano a livello di programma e producono un'uscita pulita.

## 2026-09-03 (4)

### `audit-nodo.py`: quattro profili in più, e un filtro per le VM spente

Su richiesta, dopo il primo uso reale: quattro tipologie di VM che il parco Domarc ha spesso e la guida-carico originale non copriva.

- **Replica** — VM di replica/DR: cita `manuale §4.5`, con l'avvertenza di non avere `onboot` insieme alla primaria (rischio di conflitto IP/hostname) e di verificare che la schedulazione `pvesr` esista davvero
- **Test / sviluppo** — CPU generica accettata, nessuna protezione richiesta, con l'avvertenza di verificare che non riparta da sola col nodo
- **Backup server (PBS o Veeam)** — cita `manuale §12`: storage con checksum per il datastore PBS, storage file-level per Veeam, e la domanda se il disco del repository debba restare fuori dal backup di se stesso
- **Proxy / reverse proxy** — variante del profilo application/web mirata sul multiqueue su tutte le interfacce

**`--solo-accese`**: salta le VM spente. Di default il comportamento non cambia (tutte le VM, come prima) — utile perché repliche e VM di test sono spesso ferme per definizione, e altrimenti affollano il report di rilievi su macchine che nessuno sta usando in quel momento.

Verificato di nuovo sul cluster di prova: `--solo-accese` passa da 13 a 10 VM controllate (le 3 spente escluse correttamente); i profili Replica e Proxy applicati a due VM reali producono rilievi coerenti.

## 2026-09-03 (3)

### `audit-nodo.py` — nuovo: la guida-carico diventa uno script di audit

Uno script Python (stdlib, nessuna dipendenza) che si collega **via SSH a un nodo Proxmox da un Mac** e confronta la configurazione rilevata con le soglie già documentate in `archivio/guida-configurazione-vm-proxmox-per-carico.md` — non re-inventa i controlli, legge la matrice a 9 profili della Parte 3 e i parametri della Parte 1 e ne fa un motore di regole.

- **Solo lettura**: `qm config`, `pvesm status`, `corosync-cfgtool -s`, `zpool list`, mai un comando che scrive
- **`--host utente@ip`**: gira dal Mac del tecnico, i comandi passano per SSH, non lascia nulla sul nodo del cliente — nato da un'osservazione dell'utente a metà lavoro, che ha cambiato l'architettura da "script da copiare sul nodo" a "strumento centrale in `sh()`, locale o remoto a seconda di un flag"
- **Chiede il profilo di carico VM per VM** (i 9 della guida: Domain Controller, File server, Application/web, Database, Appliance di rete, Log server/SIEM, Terminal/VDI, Monitoraggio, Legacy) e applica le regole non negoziabili di quel profilo, non solo i controlli generali
- **`--profili` / `--salva-profili`**: le risposte si salvano in JSON e si riusano al giro successivo, senza richiedere tutto da capo
- Severità **BLOCCANTE / attenzione / info**, stesso linguaggio del resto della documentazione; `--output` salva anche un report Markdown

**Verificato su due cluster reali**, non solo in locale: il cluster di prova (`<nodo-cluster>`, 13 VM) e un secondo ambiente indipendente (`<nodo-singolo>`, 20 VM) — inclusa una prova mirata: classificare forzatamente una VM non-database come "Database server" per confermare che scattano i 🔴 attesi (CPU type sconsigliata, ballooning non disattivato).

**Tre difetti di parsing trovati e corretti proprio grazie a quel test dal vivo — nessuno emerso dai controlli locali, perché serviva l'output reale di un nodo:**
1. La sonda di presenza (`qm --help`) usava una sintassi che la CLI di Proxmox non riconosce: esce con stato 255. La sintassi corretta è `qm help`
2. `pvesm status` ha 7 colonne (`Name Type Status Total Used Available %`), non 6: la percentuale letta era la colonna "Available (KiB)", producendo occupazioni di storage con svariati zeri in più
3. Il parsing di `corosync-cfgtool -s` assumeva un formato `link: N addr: X` su una riga sola; il formato reale è `LINK ID N` seguito da `addr = X` sulla riga successiva. La vecchia espressione non trovava mai nulla e segnalava sempre "0 anelli attivi", un falso allarme sistematico su ogni cluster sano

