"""I formati verificati su nodi reali (PVE 9.2, 2026-09-03/04). Ogni test è un
formato che, immaginato invece che letto, aveva già prodotto un parser
sbagliato: se uno di questi cambia, deve fallire il cancello, non il tecnico."""
import importlib.util
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("audit_nodo", Path(__file__).resolve().parents[1] / "audit-nodo.py")
an = importlib.util.module_from_spec(spec)
sys.modules["audit_nodo"] = an
spec.loader.exec_module(an)

SMART_ATA = """=== START OF READ SMART DATA SECTION ===
SMART overall-health self-assessment test result: PASSED

ID# ATTRIBUTE_NAME          FLAG     VALUE WORST THRESH TYPE      UPDATED  WHEN_FAILED RAW_VALUE
  5 Reallocated_Sector_Ct   0x0033   100   100   010    Pre-fail  Always       -       0
  9 Power_On_Hours          0x0032   076   076   000    Old_age   Always       -       21357
190 Airflow_Temperature_Cel 0x0022   060   050   040    Old_age   Always       -       40
197 Current_Pending_Sector  0x0012   100   100   000    Old_age   Always       -       0
199 UDMA_CRC_Error_Count    0x003e   200   200   000    Old_age   Always       -       3
"""

SMART_NVME = """SMART overall-health self-assessment test result: PASSED
Critical Warning:                   0x00
Temperature:                        65 Celsius
Available Spare:                    100%
Percentage Used:                    8%
Power On Hours:                     12,985
Media and Data Integrity Errors:    0
"""


def test_smart_ata_non_confonde_when_failed_con_un_guasto():
    """La colonna WHEN_FAILED contiene 'FAILED' su ogni disco sano (bug 2026-09-04)."""
    r = an.parse_smart(SMART_ATA, "/dev/sda")
    assert r["salute"] == "PASSED"
    assert r["ata_reallocated"] == 0 and r["ata_pending"] == 0
    assert r["ata_crc"] == 3 and r["power_on_hours"] == 21357 and r["temperatura"] == 40


def test_smart_nvme_formato_chiave_valore():
    r = an.parse_smart(SMART_NVME, "/dev/nvme0n1")
    assert r["nvme_critical_warning"] == "0x00" and r["nvme_percentage_used"] == 8
    assert r["power_on_hours"] == 12985 and r["temperatura"] == 65


def test_nvme_caldo_ma_sano_non_e_bloccante():
    """65 °C con Critical Warning 0x00: informativo, non bloccante (verificato su disco reale)."""
    inv_nodo = {"nodo": {"disks": [{"devpath": "/dev/nvme0n1", "model": "X", "health": "PASSED", "wearout": 92}],
                         "smart": {"/dev/nvme0n1": SMART_NVME}}}
    e = an.Esito()
    an.controlla_hardware("n1", inv_nodo, e)
    assert e.conta(an.BLOCCANTE) == 0


CFGTOOL = """Local node ID 2, transport knet
LINK ID 0 udp
	addr	= 192.168.16.1
	status:
		nodeid:          1:	connected
		nodeid:          2:	localhost
		nodeid:          3:	connected
LINK ID 1 udp
	addr	= 192.168.40.1
	status:
		nodeid:          1:	connected
		nodeid:          2:	localhost
		nodeid:          3:	disconnected
"""


def test_cfgtool_multiriga_due_anelli():
    """Il formato è multiriga: una regex su una riga sola contava sempre 0 anelli (2026-09-03)."""
    link = an.parse_cfgtool(CFGTOOL)
    assert [l["addr"] for l in link] == ["192.168.16.1", "192.168.40.1"]
    assert link[1]["nodi"]["3"] == "disconnected"


PVEPERF_ZFS = """CPU BOGOMIPS:      121369.44
REGEX/SECOND:      7314912
HD SIZE:           10885.91 GB (ZFS-LARGE)
FSYNCS/SECOND:     96.60
DNS EXT:           28.81 ms
DNS INT:           1001.23 ms (domarc.it)
"""


def test_pveperf_su_zfs_non_inventa_letture():
    p = an.parse_pveperf(PVEPERF_ZFS)
    assert p["fsync_s"] == 96.6 and p["dns_int_ms"] == 1001.23
    assert "read_mbs" not in p and "seek_ms" not in p


def test_parse_reti_modello_e_la_chiave_del_mac():
    reti = an.parse_reti({"net0": "vmxnet3=DE:AD:BE:EF:00:01,bridge=vmbr0,tag=4,queues=4"})
    assert reti[0]["modello"] == "vmxnet3" and reti[0]["bridge"] == "vmbr0" and reti[0]["queues"] == "4"


def test_nomi_file_codice_cliente_ip():
    inv, rep = an.nomi_file_report(Path("/tmp"), "C0123", "Rossi Srl", "root@192.168.40.1")
    assert inv.name == "C0123_Rossi-Srl_192.168.40.1_inventory.md"
    assert rep.name == "C0123_Rossi-Srl_192.168.40.1_report.md"
    inv, _ = an.nomi_file_report(Path("/tmp"), "", "PX-NAS", "PX-NAS")
    assert inv.name == "PX-NAS_inventory.md"


def test_drift_di_due_ore_esatte_e_solo_informativo():
    vm = an.VM(vmid="1", nome="chr", nodo="n", config={"agent": "1", "cpu": "host", "memory": "1024"},
               status={"status": "running", "agent": 1}, agent={"ora": (1_000_000 + 7200) * 10**9, "ora_host": 1_000_000})
    inv = {"nodi": {"n": {"nodo": {}}}, "cluster": {}}
    e = an.Esito()
    an.controlla_generali(vm, inv, e)
    orologio = [r for r in e.rilievi if "Orologio" in r.messaggio]
    assert orologio and orologio[0].livello == an.INFO


def _vm(nome, ostype="l26", pretty=None):
    ag = {"osinfo": {"pretty-name": pretty}} if pretty else {}
    return an.VM(vmid="1", nome=nome, nodo="n", config={"name": nome, "ostype": ostype}, agent=ag)


def test_suggerimento_profilo_dal_nome_e_dal_so():
    assert an.suggerisci_profilo(_vm("DA-DC01")) == "1"
    assert an.suggerisci_profilo(_vm("DA-SQL12")) == "2"
    assert an.suggerisci_profilo(_vm("DA-3CX-SBC")) == "4"
    assert an.suggerisci_profilo(_vm("PX-veeam-01")) == "5"
    assert an.suggerisci_profilo(_vm("DA-RDH")) == "6"
    assert an.suggerisci_profilo(_vm("TMPL-WIN-2022")) == "7"
    assert an.suggerisci_profilo(_vm("DA-SNS-replica")) == "7"   # replica vince sull'indizio "firewall"
    assert an.suggerisci_profilo(_vm("INTEGRA3CX")) == an.NON_CLASSIFICATA   # nessun indizio: nessuna proposta


def test_conversione_profili_versione_1():
    """I 13 profili della versione 1 finiscono nei 7 di oggi; un file già in versione 2 resta com'è."""
    v1 = {"100": "4", "101": "13", "102": "12", "103": "0", "104": "9"}
    assert an.converti_profili(v1) == {"100": "2", "101": "4", "102": "5", "103": "0", "104": "7"}
    v2 = {"_versione": "2", "100": "3"}
    assert an.converti_profili(v2) == {"100": "3"}
    assert set(an.CONVERSIONE_PROFILI_V1.values()) <= set(an.PROFILI) | {an.NON_CLASSIFICATA}


# ── le regole del manuale dentro il report ──────────────────────────────────

def test_nessun_blocco_interno_nelle_regole():
    """Il manuale marca [INTERNO] valutazioni Domarc e casi di clienti. Questo
    repository è pubblico: non devono uscire, né nel testo né altrove nel file
    generato (incident 2026-06-16, credenziali in un repo)."""
    generato = Path(__file__).resolve().parents[1] / "fonti_manuale.py"
    assert "[INTERNO]" not in generato.read_text(encoding="utf-8")
    for chiave, v in an.REGOLE.items():
        assert "[INTERNO]" not in v["testo"], chiave


def test_ogni_citazione_ha_il_suo_testo():
    """Un rilievo che cita «manuale §8.3 › Cache mode» deve trovare quel
    paragrafo: senza, il report rimanda a un documento che il lettore non ha."""
    radice = Path(__file__).resolve().parents[1]
    fonti_di_regole = [radice / "audit-nodo.py", radice / "strumenti" / "analizza-vcenter.py"]
    codice = "\n".join(f.read_text(encoding="utf-8") for f in fonti_di_regole if f.is_file())
    citate = {a.strip().rstrip(",;.") for a in an._RE_ANCORA.findall(codice)}
    mancanti = sorted(a for a in citate if a not in an.REGOLE)
    assert not mancanti, f"citazioni senza testo (rigenerare con strumenti/estrai-fonti.py): {mancanti}"


def test_le_regole_hanno_testo_e_origine():
    for chiave, v in an.REGOLE.items():
        assert len(v["testo"].strip()) > 80, f"{chiave}: testo troppo corto"
        assert v.get("origine") or v.get("file"), f"{chiave}: senza origine"


def test_una_citazione_puo_nominare_piu_regole():
    assert an.ancore_di("manuale §9.2, §9.6, §12.1") == ["§9.2", "§9.6", "§12.1"]
    # il titolo di una sottosezione contiene virgole: non va spezzato
    assert an.ancore_di("manuale §8.2 › Shares, hugepages, KSM") == ["§8.2 › Shares, hugepages, KSM"]
    assert an.ancore_di("blockstat") == ["blockstat"]
    assert an.ancore_di("") == []


def test_appendice_riporta_il_testo_della_regola_citata():
    """È il punto di tutto: il report deve bastare a sé stesso."""
    e = an.Esito()
    e.add(an.BLOCCANTE, "VM 1 (prova)", "cache=unsafe", "manuale §8.3 › Cache mode")
    md = "\n".join(an.sezione_regole_md(e))
    assert "## Le regole applicate" in md
    assert "### manuale §8.3 › Cache mode" in md
    assert an.REGOLE["§8.3 › Cache mode"]["testo"].splitlines()[0] in md
    # una regola non citata non compare
    assert "§9.4" not in md


def test_invio_al_portale_e_codice_distinto_dal_codice_cliente():
    """`--codice` è il codice CLIENTE (finisce nel nome dei file), `--codice-portale`
    è la chiave d'accesso al portale. Averli chiamati uguale faceva fallire
    argparse all'avvio: un guasto che il tecnico avrebbe scoperto davanti al
    cluster (2026-09-09)."""
    import subprocess
    import sys
    from pathlib import Path
    aiuto = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / "audit-nodo.py"), "--help"],
                           capture_output=True, text=True, timeout=60)
    assert aiuto.returncode == 0, aiuto.stderr
    assert "--codice CODCLI" in aiuto.stdout
    assert "--codice-portale" in aiuto.stdout
    assert "--invia" in aiuto.stdout


def test_le_domande_a_terminale_sono_opzionali():
    """Una sola versione dello strumento, non due: `--senza-domande` la rende
    silenziosa, e `--invia` lo implica perché le tipologie le gestisce il
    portale — chiederle anche qui raccoglierebbe due volte la stessa decisione
    senza sapere quale vale (2026-09-09)."""
    import subprocess
    import sys
    from pathlib import Path
    aiuto = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / "audit-nodo.py"), "--help"],
                           capture_output=True, text=True, timeout=60)
    assert "--senza-domande" in aiuto.stdout
    sorgente = (Path(__file__).resolve().parents[1] / "audit-nodo.py").read_text(encoding="utf-8")
    assert 'not getattr(args, "invia", None)' in sorgente, "l'invio deve spegnere le domande"


# ── rilievi solo sulle macchine accese ──────────────────────────────────────

class _VMFinta:
    def __init__(self, status=None, lista=None):
        self.status, self.lista = status, lista


def test_spenta_e_quello_che_dice_proxmox():
    """Il filtro è il campo Stato, non una deduzione: acceso è `running`."""
    assert an.e_spenta(_VMFinta(status={"status": "stopped"}))
    assert not an.e_spenta(_VMFinta(status={"status": "running"}))
    # lo stato può arrivare dall'elenco invece che dallo stato puntuale
    assert an.e_spenta(_VMFinta(status={}, lista={"status": "stopped"}))


def test_stato_sconosciuto_non_e_spenta():
    """Se lo stato manca — nodo che non ha risposto, raccolta parziale — la VM
    resta nei rilievi: meglio un rilievo di troppo che una macchina sparita in
    silenzio dal report di un cliente."""
    assert not an.e_spenta(_VMFinta(status=None, lista=None))
    assert not an.e_spenta(_VMFinta(status={}, lista={}))


# ── coerenza del cluster ────────────────────────────────────────────────────

def _nodo(rete=None, ip_link="", **extra):
    return {"nodo": {"network": rete or [], "ip_link": ip_link, **extra}, "vms": {}, "lxc": {}}


def test_vlan_con_reti_diverse_e_bloccante():
    """Il difetto trovato su OpenCRM il 2026-09-10: la stessa VLAN con un'altra
    rete su un nodo. Non si vede da nessun nodo preso da solo, e rompe la
    migrazione senza avvisare — la VM parte e si trova altrove."""
    inv = {"nodi": {
        "A": _nodo([{"iface": "vlan20", "type": "vlan", "vlan-id": "20", "cidr": "172.18.20.1/24"}]),
        "B": _nodo([{"iface": "vlan20", "type": "vlan", "vlan-id": "20", "cidr": "172.20.20.2/24"}]),
    }}
    e = an.Esito()
    an.controlla_coerenza_rete(inv, e)
    b = [r for r in e.rilievi if r.livello == an.BLOCCANTE and "VLAN 20" in r.messaggio]
    assert len(b) == 1
    # il rilievo mostra i valori a confronto, non solo l'anomalia
    assert "172.18.20.1/24" in b[0].messaggio and "172.20.20.2/24" in b[0].messaggio


def test_stessa_vlan_stessa_rete_non_e_un_rilievo():
    inv = {"nodi": {
        "A": _nodo([{"iface": "vlan20", "type": "vlan", "vlan-id": "20", "cidr": "172.18.20.1/24"}]),
        "B": _nodo([{"iface": "vlan20", "type": "vlan", "vlan-id": "20", "cidr": "172.18.20.2/24"}]),
    }}
    e = an.Esito()
    an.controlla_coerenza_rete(inv, e)
    assert not [r for r in e.rilievi if "VLAN 20" in r.messaggio]


def test_un_nodo_solo_non_genera_coerenza():
    """Le regole di coerenza confrontano: con un host solo non c'è niente da
    confrontare e devono tacere, non inventare."""
    inv = {"nodi": {"A": _nodo([{"iface": "vlan20", "type": "vlan", "vlan-id": "20", "cidr": "10.0.0.1/24"}])}}
    e = an.Esito()
    an.controlla_coerenza_rete(inv, e)
    an.controlla_coerenza_host(inv, e)
    assert e.rilievi == []


def test_catena_fisica_arriva_agli_slave():
    rete = {
        "vlan30": {"iface": "vlan30", "type": "vlan", "vlan-raw-device": "vmbr_int"},
        "vmbr_int": {"iface": "vmbr_int", "type": "bridge", "bridge_ports": "bond50"},
        "bond50": {"iface": "bond50", "type": "bond", "slaves": "eth0 eth1"},
    }
    assert an._sotto(rete, "vlan30") == {"vmbr_int", "bond50", "eth0", "eth1"}


def test_mtu_ignora_le_interfacce_effimere():
    """`tap*` e `fwbr*` compaiono e spariscono con le VM: confrontarle fra i
    nodi produrrebbe divergenze che non significano niente."""
    testo = ("1: lo: <LOOPBACK> mtu 65536 qdisc noqueue\n"
             "2: bond50: <BROADCAST> mtu 9000 qdisc noqueue\n"
             "3: tap100i0: <BROADCAST> mtu 1500 qdisc pfifo\n")
    assert an.mtu_di({"nodo": {"ip_link": testo}}) == {"bond50": 9000}


def test_eta_della_replica_si_misura_dalla_raccolta_non_da_adesso():
    """L'incidente del 2026-09-10: rianalizzando un JSON di tre ore prima, sette
    job in orario risultavano in ritardo di tre ore. Un'età si misura dall'ora
    che era ALLORA."""
    quando = 1789033958
    inv = {"raccolto_il": quando,
           "cluster": {"replication": [{"id": "1-0", "guest": 1}], "ha_resources": []},
           "nodi": {"A": {"nodo": {"replication": [{"id": "1-0", "last_sync": quando - 458, "fail_count": 0}]},
                          "vms": {}, "lxc": {}}}}
    e = an.Esito()
    an.controlla_replica_ha(inv, e)
    assert not [r for r in e.rilievi if "sincronizzazione" in r.messaggio]
    # e con un ritardo vero il rilievo compare
    inv["nodi"]["A"]["nodo"]["replication"][0]["last_sync"] = quando - 6 * 3600
    e2 = an.Esito()
    an.controlla_replica_ha(inv, e2)
    assert [r for r in e2.rilievi if r.livello == an.BLOCCANTE and "sincronizzazione" in r.messaggio]


def test_senza_istante_di_raccolta_la_regola_tace():
    """Meglio muta che bugiarda: una regola che misura il tempo senza sapere che
    ora era non deve scattare."""
    inv = {"cluster": {"replication": [{"id": "1-0"}], "ha_resources": []},
           "nodi": {"A": {"nodo": {"replication": [{"id": "1-0", "last_sync": 1}], "timedatectl": ""},
                          "vms": {}, "lxc": {}}}}
    assert an.istante_raccolta(inv) is None
    e = an.Esito()
    an.controlla_replica_ha(inv, e)
    assert not [r for r in e.rilievi if "sincronizzazione" in r.messaggio]


def test_migrazione_non_dichiarata_e_bloccante():
    inv = {"ingresso": "A", "cluster": {"options": {}, "replication": []},
           "nodi": {"A": _nodo(corosync_conf="node { ring0_addr: 10.9.0.1 }"), "B": _nodo()}}
    e = an.Esito()
    an.controlla_migrazione(inv, e)
    assert [r for r in e.rilievi if r.livello == an.BLOCCANTE and "rete di migrazione" in r.messaggio]


def test_bond_con_un_solo_membro_non_e_ridondante():
    inv = {"nodi": {"A": _nodo([{"iface": "bond0", "type": "bond", "slaves": "eth0"}])}}
    e = an.Esito()
    an.controlla_rete_nodo("A", inv["nodi"]["A"], inv, e)
    assert [r for r in e.rilievi if r.livello == an.BLOCCANTE and "bond0" in r.messaggio]


def test_categoria_coerenza_e_prima_nel_report():
    """I confronti fra nodi non appartengono a nessun nodo: vanno letti insieme,
    e per primi."""
    assert an.categoria_di("Coerenza — rete") == "Coerenza del cluster"
    assert an.ORDINE_CATEGORIE[0] == "Coerenza del cluster"


# ── firewall: i due interruttori ────────────────────────────────────────────

def _cluster(fw_options=None, fw_rules=None, **extra):
    return {"ingresso": "A", "cluster": {"fw_options": fw_options, "fw_rules": fw_rules or [], **extra},
            "nodi": {}}


def test_datacenter_acceso_e_host_spento_e_bloccante():
    """Il difetto trovato su OpenCRM il 2026-09-10, e il piu' frequente in
    assoluto: l'interruttore del datacenter e' acceso, quello degli host no, e
    `pve-firewall status` risponde comunque «enabled/running». Non si vede
    guardando un lato solo."""
    inv = _cluster({"enable": 1}, [{"action": "ACCEPT", "dport": "22"}])
    inv["nodi"] = {"A": {"nodo": {"fw_options": {"enable": 0}}, "vms": {}, "lxc": {}},
                   "B": {"nodo": {"fw_options": {"enable": 0}}, "vms": {}, "lxc": {}}}
    e = an.Esito()
    an.controlla_firewall(inv, e)
    b = [r for r in e.rilievi if r.livello == an.BLOCCANTE]
    assert any("SPENTO sull'host" in r.messaggio for r in b)
    assert any("nessun host che le applica" in r.messaggio for r in b)


def test_firewall_coerente_e_acceso_ovunque_non_e_un_rilievo():
    inv = _cluster({"enable": 1}, [{"action": "ACCEPT", "dport": "8006"}])
    inv["nodi"] = {"A": {"nodo": {"fw_options": {"enable": 1, "policy_in": "DROP"}}, "vms": {}, "lxc": {}}}
    e = an.Esito()
    an.controlla_firewall(inv, e)
    assert not [r for r in e.rilievi if r.livello == an.BLOCCANTE]


def test_accendere_il_firewall_senza_lasciarsi_una_porta_si_segnala():
    """Politica DROP e nessuna regola che ammetta 8006 o 22: Proxmox apre da
    solo alla propria rete locale, quindi si chiude fuori chi arriva da
    un'altra. Da valutare, non bloccante (PXM-21)."""
    inv = _cluster({"enable": 1}, [{"action": "ACCEPT", "dport": "443"}])
    inv["nodi"] = {"A": {"nodo": {"fw_options": {"enable": 1, "policy_in": "DROP"}}, "vms": {}, "lxc": {}}}
    e = an.Esito()
    an.controlla_firewall(inv, e)
    assert [r.livello for r in e.rilievi if "chiude fuori" in r.messaggio] == [an.ATTENZIONE]


def test_raccolta_vecchia_senza_firewall_non_genera_niente():
    """Le raccolte fatte prima che queste chiamate esistessero non devono
    diventare cluster «senza firewall»: l'assenza del dato non e' un difetto."""
    inv = {"ingresso": "A", "cluster": {}, "nodi": {"A": {"nodo": {}, "vms": {}, "lxc": {}}}}
    e = an.Esito()
    an.controlla_firewall(inv, e)
    an.controlla_ceph_dettaglio(inv, e)
    an.controlla_notifiche(inv, e)
    assert e.rilievi == []


# ── Ceph ────────────────────────────────────────────────────────────────────

def test_pool_con_una_copia_sola_e_perdita_di_dati():
    inv = {"ingresso": "A",
           "nodi": {"A": {"nodo": {"ceph_pool": [{"pool_name": "vm", "size": 2, "min_size": 1}]}, "vms": {}, "lxc": {}}},
           "cluster": {"ceph": {}}}
    e = an.Esito()
    an.controlla_ceph_dettaglio(inv, e)
    messaggi = " ".join(r.messaggio for r in e.rilievi if r.livello == an.BLOCCANTE)
    assert "size 2" in messaggi and "min_size 1" in messaggi


def test_flag_noout_dimenticato_e_bloccante():
    """Si mette durante una manutenzione e si toglie dopo. Lasciato acceso,
    Ceph non ripara piu' da solo e nessuno se ne accorge finche' non serve."""
    inv = {"ingresso": "A",
           "nodi": {"A": {"nodo": {"ceph_pool": []}, "vms": {}, "lxc": {}}},
           "cluster": {"ceph": {"osdmap": {"flags": "sortbitwise,noout"}}}}
    e = an.Esito()
    an.controlla_ceph_dettaglio(inv, e)
    assert [r for r in e.rilievi if r.livello == an.BLOCCANTE and "noout" in r.messaggio]


def test_due_monitor_non_fanno_quorum():
    inv = {"ingresso": "A",
           "nodi": {"A": {"nodo": {"ceph_pool": []}, "vms": {}, "lxc": {}}},
           "cluster": {"ceph": {"monmap": {"mons": [{"public_addr": "10.0.0.1:6789/0"},
                                                    {"public_addr": "10.0.0.2:6789/0"}]}}}}
    e = an.Esito()
    an.controlla_ceph_dettaglio(inv, e)
    assert [r for r in e.rilievi if r.livello == an.BLOCCANTE and "monitor" in r.messaggio]


# ── notifiche ───────────────────────────────────────────────────────────────

def test_senza_matcher_un_backup_fallito_non_lo_sa_nessuno():
    inv = {"ingresso": "A", "nodi": {},
           "cluster": {"notif_endpoints": [{"name": "smtp"}], "notif_matchers": [], "backup": []}}
    e = an.Esito()
    an.controlla_notifiche(inv, e)
    assert [r for r in e.rilievi if r.livello == an.BLOCCANTE and "matcher" in r.messaggio]


def test_backup_su_storage_locale_in_un_cluster_e_bloccante():
    """Se si perde il nodo si perdono i backup con lui."""
    inv = {"ingresso": "A",
           "nodi": {"A": {"nodo": {}, "vms": {}, "lxc": {}}, "B": {"nodo": {}, "vms": {}, "lxc": {}}},
           "cluster": {"notif_endpoints": [], "notif_matchers": [{"name": "x"}],
                       "storage_def": [{"storage": "local", "shared": 0}],
                       "backup": [{"id": "j1", "storage": "local"}]}}
    e = an.Esito()
    an.controlla_notifiche(inv, e)
    assert [r for r in e.rilievi if r.livello == an.BLOCCANTE and "locale a un nodo" in r.messaggio]


# ── i comandi proposti ──────────────────────────────────────────────────────
# Il rischio di questa parte non e' sbagliare un comando: e' emetterne due che
# si disfano a vicenda. `qm set` riscrive l'intero valore, quindi il secondo
# cancella quello che ha appena messo il primo.

def test_due_comandi_sullo_stesso_parametro_diventano_uno():
    """Visto il 2026-09-10 appena i comandi sono nati: la regola di profilo
    voleva `--cpu host`, quella generale `--cpu x86-64-v2-AES`, sulla stessa
    macchina. Lanciati in fila, il secondo disfa il primo."""
    e = an.Esito()
    e.add(an.ATTENZIONE, "VM 100 (fw) @A — profilo Rete", "Raccomandato CPU type 'host'.", "manuale §9.5",
          comando="qm set 100 --cpu host")
    e.add(an.ATTENZIONE, "VM 100 (fw) @A", "CPU type kvm64.", "manuale §8.1",
          comando="qm set 100 --cpu x86-64-v2-AES")
    testo = "\n".join(an.sezione_comandi_md(e))
    assert testo.count("qm set 100 --cpu") == 1
    # e vince quella che sa cosa fa la macchina
    assert "--cpu host" in testo and "x86-64-v2-AES" not in testo


def test_i_comandi_di_una_macchina_stanno_in_un_blocco_solo():
    """I rilievi di profilo e quelli generali hanno ambiti diversi per la stessa
    VM: in due blocchi separati chi legge ne applica meta'."""
    e = an.Esito()
    e.add(an.BLOCCANTE, "VM 100 (fw) @A — profilo Rete", "Ballooning.", "manuale §9.5", comando="qm set 100 --balloon 0")
    e.add(an.ATTENZIONE, "VM 100 (fw) @A", "Protection.", "manuale §8.6", comando="qm set 100 --protection 1")
    testo = "\n".join(an.sezione_comandi_md(e))
    assert testo.count("### VM 100") == 1


def test_un_disco_riceve_un_comando_solo_con_tutti_i_parametri():
    """`qm set --scsi0` riscrive la riga intera: discard e iothread vanno
    aggiunti insieme, o il secondo comando cancella il primo."""
    cfg = {"scsi0": "local:100/vm-100-disk-0.qcow2,size=8G"}
    c = an._qm_disco("100", "scsi0", cfg, discard="on", iothread="1")
    assert c == "qm set 100 --scsi0 local:100/vm-100-disk-0.qcow2,size=8G,discard=on,iothread=1"
    # il valore che c'era resta: non si manda solo il parametro nuovo
    assert "vm-100-disk-0.qcow2" in c


def test_un_parametro_gia_presente_non_si_duplica():
    cfg = {"scsi0": "local:100/vm.qcow2,discard=ignore,size=8G"}
    c = an._qm_disco("100", "scsi0", cfg, discard="on")
    assert c.count("discard=") == 1 and "discard=on" in c


def test_un_rilievo_senza_comando_non_ne_riceve_uno_finto():
    """«VLAN 20 ha reti diverse fra i nodi» non ha un comando, ha una
    decisione. Non si inventa."""
    e = an.Esito()
    e.add(an.BLOCCANTE, "Coerenza — rete", "VLAN 20: reti IP diverse fra i nodi.", "manuale §1.3")
    assert e.agibili() == []
    assert an.sezione_comandi_md(e) == []


# ── assessment di migrazione ────────────────────────────────────────────────

def _carica_migrazione():
    import importlib.util as iu
    p = Path(__file__).resolve().parents[1] / "strumenti" / "analizza-vcenter.py"
    s = iu.spec_from_file_location("analizza_vcenter", p)
    m = iu.module_from_spec(s)
    sys.modules["analizza_vcenter"] = m
    s.loader.exec_module(m)
    return m


def test_un_disco_su_delta_e_uno_snapshot_aperto():
    """L'API REST di vSphere 8 non espone gli snapshot (404 su /snapshot,
    verificato su vCenter 8.0.3). Si riconoscono dal nome del backing, ed e'
    la cosa che conta: 11.5.1 dice di consolidare prima dell'import."""
    mig = _carica_migrazione()
    m = {"nome": "X", "acceso": True, "tools": {},
         "intera": {"disks": {"2000": {"backing": {"vmdk_file": "[DS] X/X-000001.vmdk"}, "capacity": 10 * 1024**3}}}}
    assert mig.su_delta(m)
    e = mig.an.Esito()
    mig.controlla(m, e)
    assert [r for r in e.rilievi if r.livello == mig.BLOCCANTE and "delta" in r.messaggio]


def test_un_disco_normale_non_e_uno_snapshot():
    """`X_1.vmdk` e `X.vmdk` sono dischi veri: solo il suffisso a sei cifre e'
    un delta. Confondere i due direbbe a meta' impianto di consolidare niente."""
    mig = _carica_migrazione()
    for f in ("[DS] X/X.vmdk", "[DS] X/X_1.vmdk", "[DS] X/X_12.vmdk"):
        m = {"nome": "X", "acceso": True, "tools": {},
             "intera": {"disks": {"2000": {"backing": {"vmdk_file": f}, "capacity": 1}}}}
        assert not mig.su_delta(m), f


def test_le_macchine_di_servizio_non_si_migrano():
    """vCLS-* le crea e ricrea vCenter: restano nel grezzo, spariscono dai
    conteggi e dalle schede."""
    mig = _carica_migrazione()
    dati = {"vm": {"a": {"intera": {"name": "vCLS-4c4c"}, "lista": {}},
                   "b": {"intera": {"name": "SRV-VERO"}, "lista": {}}}}
    assert [m["nome"] for m in mig.macchine(dati)] == ["SRV-VERO"]


def test_il_metodo_dipende_dalla_dimensione_e_lo_dichiara():
    """Chi legge deve poter dire «no, questa la faccio diversamente» sapendo su
    cosa ci si e' basati."""
    mig = _carica_migrazione()
    def vm(gb):
        return {"nome": "X", "acceso": True, "tools": {},
                "intera": {"disks": {"2000": {"backing": {"vmdk_file": "[DS] X/X.vmdk"},
                                              "capacity": gb * 1024**3}}}}
    assert mig.metodo(vm(100))[0] == "Import wizard ESXi"
    assert "live-import" in mig.metodo(vm(800))[0]
    assert mig.metodo(vm(2500))[0] == "Attach & Move disk"
    for gb in (100, 800, 2500):
        assert str(gb) in mig.metodo(vm(gb))[1]   # il perche' porta il numero


# ── confronto fra due verifiche nel tempo ───────────────────────────────────

def _ril(msg, ambito="Nodo A", fonte="manuale §1.3", liv=None):
    return an.Rilievo(liv or an.ATTENZIONE, ambito, msg, fonte)


def test_lo_stesso_rilievo_misurato_due_volte_non_e_due_rilievi():
    """«latenza 7,9 ms» e «latenza 8,1 ms» verso lo stesso nodo sono lo STESSO
    rilievo misurato due volte. Senza questa normalizzazione ogni verifica
    direbbe che il precedente e' stato chiuso e ne e' comparso uno nuovo,
    cioe' non direbbe niente."""
    a = _ril("Latenza 7.9 ms verso 172.18.10.2")
    b = _ril("Latenza 8.1 ms verso 172.18.10.2")
    assert an.impronta(a) == an.impronta(b)


def test_rilievi_su_oggetti_diversi_restano_distinti():
    a = _ril("Latenza 7.9 ms verso 172.18.10.2", ambito="Nodo A")
    b = _ril("Latenza 7.9 ms verso 172.18.10.2", ambito="Nodo B")
    assert an.impronta(a) != an.impronta(b)


def test_il_confronto_dice_chiusi_rimasti_e_nuovi():
    """La domanda vera non e' «quanti ne restano» ma «il lavoro fatto e'
    servito»: due bloccanti a settembre e due a ottobre possono essere quattro
    problemi diversi."""
    e1 = an.Esito(); e1.rilievi = [_ril("Ballooning attivo"), _ril("discard non attivo")]
    e2 = an.Esito(); e2.rilievi = [_ril("discard non attivo"), _ril("iothread non attivo")]
    c = an.confronta(an.rilievi_json(e1), an.rilievi_json(e2))
    assert [x["messaggio"] for x in c["chiusi"]] == ["Ballooning attivo"]
    assert [x["messaggio"] for x in c["rimasti"]] == ["discard non attivo"]
    assert [x["messaggio"] for x in c["nuovi"]] == ["iothread non attivo"]


def test_confronto_con_una_verifica_vuota():
    """La prima verifica di un cliente non ha un prima: tutto e' nuovo, niente
    e' chiuso."""
    e = an.Esito(); e.rilievi = [_ril("Ballooning attivo")]
    c = an.confronta([], an.rilievi_json(e))
    assert len(c["nuovi"]) == 1 and not c["chiusi"] and not c["rimasti"]


def test_gli_indirizzi_non_sono_misure():
    """«latenza verso 172.18.10.2» e «verso 172.18.10.3» sono due rilievi
    diversi. Azzerando anche gli indirizzi si fondevano in uno: visto sulla
    raccolta vera, 212 rilievi diventavano 200 impronte."""
    a = _ril("Latenza 7.9 ms verso 172.18.10.2")
    b = _ril("Latenza 7.9 ms verso 172.18.10.3")
    assert an.impronta(a) != an.impronta(b)
    # e la misura resta una misura
    c = _ril("Latenza 8.4 ms verso 172.18.10.2")
    assert an.impronta(a) == an.impronta(c)


def test_due_dischi_della_stessa_macchina_sono_due_rilievi():
    """Un numero attaccato a una parola e' un NOME, non una misura: `scsi0` e
    `scsi1` identificano due dischi. Azzerandoli si fondevano, e la verifica
    diceva che uno dei due era stato sistemato."""
    a = _ril("Disco scsi0: iothread non attivo.", ambito="VM 121 (web) @A")
    b = _ril("Disco scsi1: iothread non attivo.", ambito="VM 121 (web) @A")
    assert an.impronta(a) != an.impronta(b)
    # ma la misura resta misura
    c = _ril("166 aggiornamenti disponibili.")
    d = _ril("111 aggiornamenti disponibili.")
    assert an.impronta(c) == an.impronta(d)


def test_lo_strumento_di_migrazione_trova_il_motore_in_entrambe_le_disposizioni():
    """Nel repository sta in `strumenti/` col motore nella cartella sopra; una
    volta pubblicato nel portale stanno affiancati. Cercare in un posto solo
    funziona in prova e fallisce in esercizio: successo il 2026-09-10, raccolta
    arrivata e analisi no."""
    testo = (Path(__file__).resolve().parents[1] / "strumenti" / "analizza-vcenter.py").read_text(encoding="utf-8")
    assert 'QUI / "audit-nodo.py"' in testo and 'QUI.parent / "audit-nodo.py"' in testo


def test_la_prontezza_non_e_un_secondo_elenco_di_regole():
    """«Pronto a ricevere?» sono gli STESSI rilievi di «e' sano?», raggruppati
    come li chiede 11.4. Scrivere regole nuove creerebbe due elenchi della
    stessa cosa, destinati a divergere."""
    e = an.Esito()
    e.add(an.BLOCCANTE, "Cluster — migrazione", "Nessuna rete di migrazione dichiarata.", "manuale §1.3")
    e.add(an.ATTENZIONE, "Coerenza — host", "Kernel diverso fra i nodi.", "manuale §19.3")
    testo = "\n".join(an.sezione_prontezza_md(e))
    assert "da sistemare" in testo and "Rete" in testo and "Sistema" in testo
    # nessun rilievo inventato: la sezione riusa quelli che ci sono
    assert len(e.rilievi) == 2


def test_un_impianto_senza_rilievi_e_a_posto():
    e = an.Esito()
    testo = "\n".join(an.sezione_prontezza_md(e))
    assert testo.count("a posto") == 4


def test_la_prontezza_si_chiede_con_prontezza():
    """Proxmox e' indipendente da vSphere: la lettura «pronto a ricevere» (11.4)
    compare solo se qualcuno la chiede, perche' un cluster gia' migrato — o
    mai stato altro — non deve leggersi pronto a ricevere niente."""
    aiuto = Path(__file__).resolve().parents[1] / "audit-nodo.py"
    testo = aiuto.read_text(encoding="utf-8")
    assert '"--prontezza"' in testo
    assert 'if getattr(ARGOMENTI, "prontezza", False):' in testo


def test_la_precompilazione_parla_la_lingua_del_questionario():
    """Le risposte negative devono essere ESATTAMENTE «Nessuna»: il questionario
    riconosce il no con /^(no|nessun[ao]?|niente)$/, e «Nessuna: tutti i dischi
    sono VMDK» sarebbe stata letta come un ELENCO di RDM, cioe' un blocco. I
    campi composti si scrivono id.sotto, e il select vuole «Sì»/«No»."""
    mig = _carica_migrazione()
    dati = {"host": [{"host": "h1"}, {"host": "h2"}], "datastore": [{"name": "DS1", "type": "VMFS"}],
            "vm": {"a": {"intera": {"name": "SRV", "disks": {"2000": {"backing": {"vmdk_file": "[DS1] SRV/SRV.vmdk",
                   "type": "VMDK_FILE"}, "capacity": 100 * 1024**3}}}, "lista": {"name": "SRV"}}}}
    c = mig.precompila(dati)["campi"]
    assert c["esxi_host_numero.numero"] == "2"
    assert c["vm_numero_tb.vm"] == "1" and c["vm_numero_tb.tb"] == "0.1"
    assert c["sp_rdm"] == "Nessuna" and c["sp_snapshot"] == "Nessuna" and c["caratteri_speciali_vm"] == "Nessuno"
    assert c["feat_vsan"] == "No"
    import re
    negativo = re.compile(r"^\s*(no|nessun[ao]?|niente|none|n/a|-{1,2}|0)\s*$", re.I)
    for k in ("sp_rdm", "sp_snapshot", "caratteri_speciali_vm"):
        assert negativo.match(c[k]), f"{k} non verrebbe letto come «no»"


# ── operazioni I/O fallite: il numero da solo non dice la causa (§20.4) ──────
# DTS, 2026-09-14: 14 scritture rifiutate in 79 giorni su 500 milioni di
# operazioni, con zpool sano, kernel senza errori e SMART a posto — dette
# «bloccanti» mandavano a cercare un guasto di storage che non c'era.

def test_poche_io_fallite_su_milioni_sono_un_episodio_non_un_blocco():
    st = {"blockstat": {"scsi0": {"rd_operations": 58_104_236, "wr_operations": 303_372_122,
                                  "flush_operations": 106_579_209, "failed_wr_operations": 7}}}
    l = an.latenze_blockstat(st)["scsi0"]
    assert l["failed"] == 7 and l["ops"] == 468_055_567
    grave = l["failed"] >= 50 or (l["ops"] and l["failed"] / l["ops"] >= 1e-5)
    assert not grave


def test_molte_io_fallite_restano_bloccanti():
    st = {"blockstat": {"scsi0": {"rd_operations": 1000, "wr_operations": 1000, "failed_wr_operations": 3}}}
    l = an.latenze_blockstat(st)["scsi0"]
    assert l["failed"] / l["ops"] >= 1e-5            # 3 su 2.000: frazione misurabile
    st = {"blockstat": {"scsi0": {"rd_operations": 10**9, "failed_rd_operations": 60}}}
    assert an.latenze_blockstat(st)["scsi0"]["failed"] >= 50


def test_la_regola_delle_io_fallite_rimanda_al_manuale():
    """Prima citava «blockstat», il nome della fonte: chi leggeva il report non
    trovava nessun rimando che dicesse cosa significa e cosa controllare."""
    import inspect
    src = inspect.getsource(an.controlla_vm) if hasattr(an, "controlla_vm") else Path(an.__file__).read_text(encoding="utf-8")
    riga = next(r for r in src.splitlines() if "operazioni I/O fallite dall'avvio" in r)
    blocco = src[src.index(riga):src.index(riga) + 700]
    assert 'manuale §20.4' in blocco


def test_cadenza_replica_legge_gli_orari_come_orari_non_come_intervalli():
    """DTS, 2026-09-14: `02:00` (una volta al giorno) letto come «ogni 2 ore»
    e `2,22:30` (alle 02:30 e alle 22:30) caduto sul default di 15 minuti →
    tre job in orario segnalati bloccanti. La cadenza di uno schedule a orari
    è il gap più lungo fra due occorrenze consecutive."""
    c = lambda s: an.cadenza_replica({"schedule": s})  # noqa: E731
    assert c("*/10") == 10 * 60
    assert c("*/30") == 30 * 60
    assert c("*/2:00") == 2 * 3600
    assert c("02:00") == 24 * 3600
    assert c("21:00") == 24 * 3600
    assert c("2,22:30") == 20 * 3600          # da 02:30 a 22:30
    assert c("mon..fri 21:00") == 72 * 3600   # da venerdì a lunedì
    assert c("sat 3:00") == 7 * 24 * 3600
    assert c("") == 15 * 60                   # senza schedule vale il default PVE
    assert c("boh") == 15 * 60                # illeggibile: stesso ripiego, non un crash


def test_replica_in_orario_con_next_sync_nel_futuro_non_e_in_ritardo():
    """I job veri di DTS: ultima sync alle 02:00 di ieri, prossima alle 02:00
    di domani, raccolta alle 00:00 — in orario. Il nodo dice QUANDO tocca:
    si usa quello, non una cadenza dedotta."""
    quando = 1789338179
    jobs = [{"id": "105-0", "schedule": "02:00", "last_sync": 1789257601, "next_sync": 1789344000, "fail_count": 0},
            {"id": "109-0", "schedule": "2,22:30", "last_sync": 1789331403, "next_sync": 1789345800, "fail_count": 0},
            {"id": "101-0", "schedule": "*/10", "last_sync": 1789337407, "next_sync": 1789338000, "fail_count": 0}]
    inv = {"raccolto_il": quando,
           "cluster": {"replication": [{"id": j["id"], "schedule": j["schedule"]} for j in jobs], "ha_resources": []},
           "nodi": {"A": {"nodo": {"replication": jobs}, "vms": {}, "lxc": {}}}}
    e = an.Esito()
    an.controlla_replica_ha(inv, e)
    assert not [r for r in e.rilievi if "sincronizzazione" in r.messaggio or "attesa" in r.messaggio]
    # scaduto da più del margine → bloccante; fallito → errore, non doppio rilievo
    jobs[0]["next_sync"] = quando - 30 * 3600
    jobs[2]["fail_count"] = 2
    jobs[2]["next_sync"] = quando - 2 * 3600
    e2 = an.Esito()
    an.controlla_replica_ha(inv, e2)
    tardi = [r for r in e2.rilievi if r.livello == an.BLOCCANTE and "105-0" in r.messaggio]
    assert len(tardi) == 1 and "attesa" in tardi[0].messaggio
    assert len([r for r in e2.rilievi if "101-0" in r.messaggio]) == 1


def _inv_nodi(**cpus):
    return {"nodi": {n: {"nodo": {"status": {"cpuinfo": {"cpus": c}}}} for n, c in cpus.items()}, "cluster": {}}


def test_piu_vcpu_delle_cpu_logiche_del_nodo_e_bloccante():
    """Proxmox non avvia una VM con più vCPU (sockets × cores) delle CPU logiche
    del nodo: `MAX <n> vcpus allowed per VM on this node` (manuale §8.1)."""
    vm = an.VM(vmid="9", nome="db", nodo="grande", config={"sockets": "2", "cores": "12", "memory": "1024"})
    e = an.Esito()
    an.controlla_generali(vm, _inv_nodi(grande=16), e)
    r = [x for x in e.rilievi if "CPU logiche" in x.messaggio]
    assert r and r[0].livello == an.BLOCCANTE and "§8.1" in r[0].fonte


def test_vcpu_oltre_il_nodo_piu_piccolo_avvisa():
    """Parte dov'è, ma l'HA o una migrazione possono portarla sul nodo più piccolo (§8.7)."""
    vm = an.VM(vmid="9", nome="db", nodo="grande", config={"cores": "24", "memory": "1024"})
    e = an.Esito()
    an.controlla_generali(vm, _inv_nodi(grande=32, piccolo=16), e)
    r = [x for x in e.rilievi if "nodo più piccolo" in x.messaggio]
    assert r and r[0].livello == an.ATTENZIONE and "§8.7" in r[0].fonte


def test_vcpu_entro_tutti_i_nodi_nessun_rilievo():
    vm = an.VM(vmid="9", nome="db", nodo="grande", config={"cores": "8", "memory": "1024"})
    e = an.Esito()
    an.controlla_generali(vm, _inv_nodi(grande=32, piccolo=16), e)
    assert not [x for x in e.rilievi if "CPU logiche" in x.messaggio or "nodo più piccolo" in x.messaggio]


# --- dischi in guasto (revisione del 26/12/2026) -------------------------------

SMART_ROTTO = """=== START OF READ SMART DATA SECTION ===
SMART overall-health self-assessment test result: FAILED!
Drive failure expected in less than 24 hours. SAVE ALL DATA.
Failed Attributes:
ID# ATTRIBUTE_NAME          FLAG     VALUE WORST THRESH TYPE      UPDATED  WHEN_FAILED RAW_VALUE
  5 Reallocated_Sector_Ct   0x0033   001   001   010    Pre-fail  Always   FAILING_NOW 2744
"""


def _smart_del_collector(tmp_path, monkeypatch, codice, testo):
    """La funzione `smart()` che gira sul nodo, con uno smartctl finto nel PATH."""
    finto = tmp_path / "smartctl"
    (tmp_path / "testo").write_text(testo)
    finto.write_text(f'#!/bin/sh\n/bin/cat "{tmp_path}/testo"\nexit {codice}\n')
    finto.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    prima = an.COLLECTOR_NODO.split('N = run("hostname")')[0]
    for segno, valore in (("__SOLO_ACCESE__", "False"), ("__PERFORMANCE__", "False"), ("__MAX_VM__", "0")):
        prima = prima.replace(segno, valore)
    spazio = {}
    exec(prima, spazio)  # noqa: S102 — è il nostro collector
    return spazio["smart"]("/dev/sda"), spazio["out"]["errori"]


def test_il_disco_che_smart_da_in_guasto_arriva_al_rapporto(tmp_path, monkeypatch):
    """smartctl esce con 8 (guasto) e 24 (guasto + attributi sotto soglia): il testo si tiene."""
    for codice in (8, 24, 64, 4):
        testo, errori = _smart_del_collector(tmp_path, monkeypatch, codice, SMART_ROTTO)
        assert testo == SMART_ROTTO and errori == [], codice
    nodo = {"nodo": {"disks": [{"devpath": "/dev/sda", "model": "X", "health": "FAILED!"}], "smart": {"/dev/sda": testo}}}
    e = an.Esito()
    an.controlla_hardware("n1", nodo, e)
    assert e.conta(an.BLOCCANTE) == 2, "la salute e i settori riallocati"


def test_il_disco_che_non_si_legge_si_dichiara(tmp_path, monkeypatch):
    testo, errori = _smart_del_collector(tmp_path, monkeypatch, 2, "Smartctl open device: /dev/sda failed\n")
    assert testo == "" and len(errori) == 1 and "/dev/sda" in errori[0] and "open device" in errori[0]


def test_senza_il_testo_di_smartctl_vale_la_salute_dell_api():
    def bloccanti(salute):
        nodo = {"nodo": {"disks": [{"devpath": "/dev/sda", "model": "X", "health": salute}], "smart": {"/dev/sda": ""}}}
        e = an.Esito()
        an.controlla_hardware("n1", nodo, e)
        return e.conta(an.BLOCCANTE)
    assert bloccanti("FAILED!") == 1
    assert [bloccanti(s) for s in ("PASSED", "OK", "UNKNOWN", "", None)] == [0] * 5


# ── quello che non si è letto non è quello che manca (PXM-09) ──────────────

def _api_del_collector(tmp_path, monkeypatch, sorgente, taglio, script):
    finto = tmp_path / "pvesh"
    finto.write_text("#!/bin/sh\n" + script + "\n")
    finto.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    prima = sorgente.split(taglio)[0]
    for segno, valore in (("__SOLO_ACCESE__", "False"), ("__PERFORMANCE__", "False"), ("__MAX_VM__", "0"),
                          ("__TUTTO_CLUSTER__", "True"), ("__SRC_B64__", "AA=="), ("__VER__", "x")):
        prima = prima.replace(segno, valore)
    spazio = {}
    exec(prima, spazio)  # noqa: S102 — è il nostro collector
    return spazio["api"], spazio["out"]["errori"]


def test_una_lettura_pvesh_fallita_si_dichiara(tmp_path, monkeypatch):
    for sorgente in (an.COLLECTOR_NODO, an.COLLECTOR_CLUSTER):
        def prepara(script, sorgente=sorgente):
            return _api_del_collector(tmp_path, monkeypatch, sorgente, 'N = run("hostname")', script)
        api, errori = prepara('echo "no quorum" >&2; exit 2')
        assert api("/cluster/backup") is None
        assert len(errori) == 1 and "/cluster/backup" in errori[0] and "no quorum" in errori[0]
        api, errori = prepara("exit 1")
        assert api("/cluster/ceph/status", facoltativo=True) is None and errori == []
        api, errori = prepara("echo guasto")
        assert api("/cluster/backup") is None and len(errori) == 1
        api, errori = prepara("echo '[]'")
        assert api("/cluster/backup") == [] and errori == []
        api, errori = prepara("exec sleep 5")
        assert api("/cluster/backup", timeout=1) is None and len(errori) == 1


def _rilievi_cluster(**cl):
    inv = {"cluster": {"status": [{"type": "cluster", "name": "CL", "quorate": 1}]
                       + [{"type": "node", "name": f"n{i}", "online": 1} for i in range(3)], **cl}, "nodi": {}}
    e = an.Esito()
    an.controlla_cluster(inv, e)
    return e, inv


def test_i_backup_non_letti_non_sono_backup_assenti():
    e, inv = _rilievi_cluster(backup=None, ha_resources=None, not_backed_up=None)
    testi = [r.messaggio for r in e.rilievi]
    assert "Nessun job di backup" not in " ".join(testi) and "Nessuna risorsa in HA" not in " ".join(testi)
    assert "Job di backup non letti" in " ".join(testi)
    md = "\n".join(an.sezione_cluster_md(inv))
    assert "**Job di backup:** non letto" in md and "**Guest senza backup:** non letto" in md
    e, inv = _rilievi_cluster(backup=[], ha_resources=[], not_backed_up=[])
    assert "Nessun job di backup" in " ".join(r.messaggio for r in e.rilievi)
    assert "**Job di backup:** 0" in "\n".join(an.sezione_cluster_md(inv))


def test_sottoscrizione_e_repository_non_letti_non_sono_assenti():
    def testi(**nodo):
        e = an.Esito()
        an.controlla_nodo("n1", {"nodo": nodo}, {"cluster": {}, "nodi": {}}, e)
        return " ".join(r.messaggio for r in e.rilievi)
    assert "Nessun repository" not in testi(subscription=None, apt_repos=None)
    ent = {"standard-repos": [{"handle": "enterprise", "status": 1}]}
    assert "apt riceve 401" not in testi(subscription=None, apt_repos=ent)
    assert "apt riceve 401" in testi(subscription={"status": "notfound"}, apt_repos=ent)
    assert "Nessun repository" in testi(subscription={"status": "notfound"}, apt_repos={"standard-repos": []})


def test_i_matcher_non_letti_non_sono_assenti():
    def testi(matcher):
        e = an.Esito()
        an.controlla_notifiche({"cluster": {"notif_endpoints": [], "notif_matchers": matcher}}, e)
        return " ".join(r.messaggio for r in e.rilievi)
    assert "Nessun matcher" not in testi(None) and "Nessun matcher" in testi([])


# ── anomalie: repository, destinazioni di backup, moduli (raccolta 2.2) ─────

ORA = 1798500000
G = 86400


def _rilievi(funzione, inv):
    e = an.Esito()
    funzione(inv, e)
    return e.rilievi


def _cerca(rilievi, testo):
    return [r for r in rilievi if testo in r.messaggio]


def _repo(uri, suite, comp="main", acceso=1):
    return {"Types": ["deb"], "URIs": [uri], "Suites": [suite], "Components": [comp], "Enabled": acceso}


BUONI = [_repo("http://deb.debian.org/debian", "trixie"), _repo("http://security.debian.org/debian-security", "trixie-security"),
         _repo("https://enterprise.proxmox.com/debian/pve", "trixie", "pve-enterprise")]


def _inv_repo(repos, **extra):
    nodo = {"status": {"pveversion": "pve-manager/9.1.4/abc"}, "subscription": {"status": "active"},
            "apt_repos": {"files": [{"path": "/etc/apt/x.sources", "repositories": repos}], "errors": [], "infos": []},
            "giri_apt": [{"endtime": ORA - G, "status": "OK"}], **extra}
    return {"raccolto_il": ORA, "cluster": {}, "nodi": {"A": {"nodo": nodo}}}


def test_repository_a_posto_nessun_rilievo():
    assert _rilievi(an.controlla_repository, _inv_repo(BUONI)) == []


def test_repository_anomali():
    r = _rilievi(an.controlla_repository, _inv_repo([
        BUONI[0], BUONI[0], _repo("http://deb.debian.org/debian", "bookworm-updates"),
        _repo("https://download.docker.com/linux/debian", "bookworm", "stable"),
        _repo("https://enterprise.proxmox.com/debian/ceph-squid", "trixie", "enterprise")], subscription={"status": "notfound"}))
    altra = _cerca(r, "un'altra versione")
    assert altra[0].livello == an.BLOCCANTE and "bookworm-updates" in altra[0].messaggio and "docker" not in altra[0].messaggio
    for testo in ("sicurezza di Debian", "Ceph attivo senza", "terze parti attivi: download.docker.com", "due volte"):
        assert len(_cerca(r, testo)) == 1, testo


def test_un_repository_spento_non_conta_comunque_sia_scritto():
    for spento in (0, False, "0"):
        assert _rilievi(an.controlla_repository, _inv_repo(BUONI + [_repo("http://deb.debian.org/debian", "bookworm", acceso=spento)])) == []


def test_elenco_dei_pacchetti_fallito_fermo_o_mai_letto():
    def testi(giri):
        return [x.messaggio for x in _rilievi(an.controlla_repository, _inv_repo(BUONI, giri_apt=giri))]
    assert "è fallito" in testi([{"endtime": ORA - 9, "status": "command failed"}, {"endtime": ORA - G, "status": "OK"}])[0]
    assert "fermo da 12 giorni" in testi([{"endtime": ORA - 12 * G, "status": "OK"}])[0]
    assert "30 giorni" in testi([])[0]
    assert testi(None) == []            # non letto non è fermo


def _inv_backup(job=None, deposito=None, presenti=None, giri=(), guest=None, **cl):
    j = {"id": "b1", "enabled": 1, "storage": "pbs", "all": 1, "schedule": "21:00", **(job or {})}
    d = {"storage": "pbs", "type": "pbs", "content": "backup", "shared": 1, "encryption-key": "aa", "prune-backups": "keep-daily=7", **(deposito or {})}
    if presenti is None:
        presenti = {"pbs": {"guest": {"100": {"ultimo": ORA - G, "quanti": 7}}, "falliti": [], "vecchi": 0, "vecchi_non_verificati": 0}}
    return {"raccolto_il": ORA, "nodi": {"A": {"nodo": {"giri_backup": list(giri)}}},
            "cluster": {"backup": [j], "storage_def": [d], "backup_presenti": presenti,
                        "resources": guest or [{"type": "qemu", "vmid": 100, "name": "dc", "node": "A"}], **cl}}


def _backup(**k):
    return _rilievi(an.controlla_destinazioni_backup, _inv_backup(**k))


def test_backup_a_posto_nessun_rilievo():
    assert _backup() == []


def test_destinazione_che_non_puo_ricevere():
    for k, testo in (({"job": {"storage": "vecchio"}}, "non esiste più"), ({"deposito": {"disable": 1}}, "è disabilitato"),
                     ({"deposito": {"content": "iso,images"}}, "non accetta backup"), ({"deposito": {"nodes": "B"}}, "non è disponibile su A")):
        assert len(_cerca(_backup(**k), testo)) == 1, testo
    assert _cerca(_backup(job={"enabled": 0, "storage": "vecchio"}), "non esiste") == []


def test_conservazione_mancante():
    assert _cerca(_backup(deposito={"prune-backups": None}), "conservazione")[0].livello == an.INFO
    assert _cerca(_backup(deposito={"prune-backups": None, "type": "nfs"}), "conservazione")[0].livello == an.ATTENZIONE


def test_esito_dei_giri_di_backup():
    ok, ko, avvisi = ({"endtime": ORA - n * G, "status": s} for n, s in ((1, "OK"), (2, "job errors"), (3, "WARNINGS: 2")))
    assert _backup(giri=[ok, avvisi]) == []
    r = _cerca(_backup(giri=[ok, ko, avvisi]), "Backup falliti")
    assert r[0].livello == an.ATTENZIONE and "1 su 3" in r[0].messaggio
    assert _cerca(_backup(giri=[ko, avvisi]), "L'ultimo backup è fallito")[0].livello == an.BLOCCANTE


def test_verifiche_fallite_e_mai_fatte():
    p = {"pbs": {"guest": {"100": {"ultimo": ORA - G}}, "falliti": ["pbs:backup/vm/100/x"], "vecchi": 5, "vecchi_non_verificati": 5}}
    r = _backup(presenti=p)
    assert _cerca(r, "Verifica FALLITA")[0].livello == an.BLOCCANTE and _cerca(r, "mai verificati: 5 su 5")


def test_guest_senza_un_backup_recente():
    def con(ultimo, **job):
        return _backup(job=job, presenti={"pbs": {"guest": {"100": {"ultimo": ultimo}} if ultimo else {}}})
    assert _cerca(con(0), "nessun backup presente")[0].livello == an.BLOCCANTE
    assert _cerca(con(ORA - 5 * G), "100 dc (5 giorni)")
    assert con(ORA - 5 * G, schedule="sat 03:00") == []      # settimanale: cinque giorni vanno bene
    assert con(0, exclude="100") == [] and con(0, all=0, vmid="101") == []
    assert _backup(presenti={}) == []                        # deposito non letto: si tace


def test_calendari_dei_job():
    casi = {"21:00": 2, "*/6:00": 2, "mon..sun 22:30": 2, "daily": 2, "sat 03:00": 8, "mon..fri 21:00": 8, "monthly": 33, "*-*-01 02:00": 33}
    assert {k: an._giorni_ammessi(k) for k in casi} == casi


def test_host_singolo_con_i_job_spenti_o_assenti():
    def rilievi(jobs):
        return _rilievi(an.controlla_cluster, {"cluster": {"status": [{"type": "node", "name": "A"}], "backup": jobs}, "nodi": {}})
    assert _cerca(rilievi([{"id": "b1", "enabled": 0}]), "Tutti i job di backup sono disabilitati")[0].livello == an.BLOCCANTE
    assert _cerca(rilievi([]), "Nessun job di backup") and _cerca(rilievi(None), "non letti")
    assert not _cerca(rilievi([{"id": "b1", "enabled": 1}]), "disabilitat")


def test_kernel_in_ordine_di_numero():
    def riavvio(gira, *installati):
        nodo = {"status": {"current-kernel": {"release": gira}}, "kernel_boot": "\n".join(f"/boot/vmlinuz-{x}" for x in installati)}
        e = an.Esito()
        an.controlla_nodo("A", {"nodo": nodo}, {"cluster": {}, "nodi": {}}, e)
        return bool(_cerca(e.rilievi, "riavvio pendente"))
    assert riavvio("6.8.12-9-pve", "6.8.12-9-pve", "6.8.12-10-pve")
    assert not riavvio("6.8.12-10-pve", "6.8.12-9-pve", "6.8.12-10-pve") and not riavvio("6.14.8-2-pve", "6.8.12-9-pve", "6.14.8-2-pve")


def _moduli(kernel="6.14.8-2-pve", bloccato="", **mo):
    base = {"virtuale": "", "dkms": "", "pacchetti": "intel-microcode 3.2 ii \n", "cpu": "vendor_id : GenuineIntel\n",
            "zfs": "zfs-2.3.4-pve1\nzfs-kmod-2.3.4-pve1\n", "avvisi_kernel": "", "fuori_albero": ["spl", "zfs"], "dichiarati_assenti": [], "schede": {}}
    return {"cluster": {}, "nodi": {"A": {"nodo": {"kernel_boot": f"/boot/vmlinuz-6.8.12-9-pve\n/boot/vmlinuz-{kernel}",
                                                  "kernel_bloccato": bloccato, "moduli": {**base, **mo}}}}}


def test_moduli_a_posto_nessun_rilievo():
    assert _rilievi(an.controlla_moduli, _moduli()) == []


def test_dkms_non_compilato_per_il_prossimo_kernel():
    vecchio = "r8168/8.053.00, 6.8.12-9-pve, x86_64: installed\n"
    r = _rilievi(an.controlla_moduli, _moduli(dkms=vecchio))
    assert len(r) == 1 and r[0].livello == an.BLOCCANTE and "6.14.8-2-pve" in r[0].messaggio
    assert _rilievi(an.controlla_moduli, _moduli(dkms=vecchio + "r8168/8.053.00, 6.14.8-2-pve, x86_64: installed\n")) == []
    assert _rilievi(an.controlla_moduli, _moduli(dkms="r8168, 8.053.00, 6.14.8-2-pve, x86_64: installed\n")) == []
    assert _cerca(_rilievi(an.controlla_moduli, _moduli(dkms="nvidia/550.1: added\n")), "nvidia/550.1 non compilato")
    # col kernel bloccato sul vecchio il modulo c'è: resta solo l'avviso del blocco
    r = _rilievi(an.controlla_moduli, _moduli(dkms=vecchio, bloccato="6.8.12-9-pve"))
    assert len(r) == 1 and "bloccato sul kernel" in r[0].messaggio


def test_microcode_zfs_e_moduli_esterni():
    assert _cerca(_rilievi(an.controlla_moduli, _moduli(pacchetti="intel-microcode  un \n")), "intel-microcode non installato")
    assert _rilievi(an.controlla_moduli, _moduli(pacchetti="", virtuale="kvm")) == []
    assert _cerca(_rilievi(an.controlla_moduli, _moduli(zfs="zfs-2.3.5-pve1\nzfs-kmod-2.3.4-pve1\n")), "diverso dai comandi")
    assert _cerca(_rilievi(an.controlla_moduli, _moduli(fuori_albero=["zfs", "r8168"])), "in uso: r8168.")
    assert _cerca(_rilievi(an.controlla_moduli, _moduli(avvisi_kernel="[ 3.1] x: disagrees about version of symbol y")), "x: disagrees")


def test_una_raccolta_vecchia_dice_che_cosa_non_e_stato_controllato():
    inv = {"cluster": {}, "nodi": {"A": {"nodo": {}}}}
    r = _rilievi(an.controlla_moduli, inv)
    assert len(r) == 1 and r[0].livello == an.INFO and "versione precedente" in r[0].messaggio
    assert _rilievi(an.controlla_repository, inv) == [] and _rilievi(an.controlla_destinazioni_backup, inv) == []


def test_i_collector_interi_girano_e_raccolgono_i_campi_nuovi(tmp_path):
    """I due collector eseguiti davvero, con un `pvesh` finto: un errore di
    battitura in uno script-stringa non lo vede nessun altro controllo."""
    import base64
    import json
    import os
    import subprocess
    import sys
    backup = [{"volid": "pbs:a", "vmid": 100, "ctime": 1000, "verification": {"state": "failed"}, "notes": "segreto"},
              {"volid": "pbs:b", "vmid": 100, "ctime": 2000}]
    finto = tmp_path / "pvesh"
    finto.write_text("#!/bin/sh\ncase \"$2\" in\n"
                     "*/content) echo '%s';;\n" % json.dumps(backup) +
                     "*/storage) echo '%s';;\n" % json.dumps([
                         {"storage": "pbs", "content": "backup", "active": 1, "shared": 1},
                         {"storage": "local", "content": "backup,iso", "active": 1, "shared": 0},
                         {"storage": "giu", "content": "backup", "active": 0, "shared": 1}]) +
                     "*/tasks) echo '[{\"id\":\"\",\"starttime\":1,\"endtime\":2,\"status\":\"job errors\",\"user\":\"root@pam\"}]';;\n"
                     "*) echo '[]';;\nesac\n")
    finto.chmod(0o755)
    nodo = an.COLLECTOR_NODO.replace("__SOLO_ACCESE__", "False").replace("__PERFORMANCE__", "False").replace("__MAX_VM__", "0")
    script = (an.COLLECTOR_CLUSTER.replace("__TUTTO_CLUSTER__", "False").replace("__VER__", "x")
              .replace("__SRC_B64__", base64.b64encode(nodo.encode()).decode()))
    # `status` del nodo vuoto ([]) non è un dizionario: il collector deve reggere
    r = subprocess.run([sys.executable, "-"], input=script, capture_output=True, text=True, timeout=60,
                       env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}"})
    inv = json.loads(r.stdout)
    assert set(inv["cluster"]["backup_presenti"]) == {"pbs"}
    d = inv["cluster"]["backup_presenti"]["pbs"]
    assert d["guest"] == {"100": {"ultimo": 2000, "quanti": 2}} and d["falliti"] == ["pbs:a"] and d["vecchi_non_verificati"] == 1
    n = next(iter(inv["nodi"].values()))["nodo"]
    assert set(n["backup_presenti"]) == {"local"} and n["giri_backup"][0]["status"] == "job errors"
    assert "dkms" in n["moduli"] and "segreto" not in r.stdout


# ── secondo giro di revisione (29/12/2026): PXM-20…23 ───────────────────────

def _migrazione(options, **cl):
    return _rilievi(an.controlla_migrazione,
                    {"ingresso": "A", "cluster": {"options": options, **cl},
                     "nodi": {"A": _nodo(corosync_conf="node { ring0_addr: 10.9.0.1 }"), "B": _nodo()}})


def test_pxm20_la_migrazione_arriva_anche_come_oggetto():
    for forma in ({"type": "secure", "network": "10.9.0.0/24"}, "type=secure,network=10.9.0.0/24", "secure,network=10.9.0.0/24"):
        r = _migrazione({"migration": forma})
        assert [x.livello for x in r if "stessa di corosync" in x.messaggio] == [an.BLOCCANTE], forma
    for forma in ({"type": "insecure"}, "type=insecure", "insecure"):
        assert _cerca(_migrazione({"migration": forma}), "in chiaro"), forma
    assert _migrazione({"migration": {"type": "secure", "network": "10.77.0.0/24"}}) == []


def test_pxm20_opzioni_non_lette_non_sono_rete_assente():
    assert _migrazione(None) == []
    assert _cerca(_migrazione({}), "Nessuna rete di migrazione")


def _firewall(dc, *host, regole=(), **cl):
    return _rilievi(an.controlla_firewall, {
        "cluster": {"fw_options": dc, "fw_rules": list(regole), **cl},
        "nodi": {f"n{i}": {"nodo": h, "vms": {}, "lxc": {}} for i, h in enumerate(host)}})


SSH = {"type": "in", "action": "ACCEPT", "macro": "SSH", "enable": 1}


def test_pxm21_sull_host_enable_assente_vale_acceso():
    host = {"fw_options": {"digest": "x"}}
    assert _firewall({"enable": 1}, host, host, regole=[SSH]) == []
    # un nodo lo scrive e l'altro no: stesso stato, nessuna differenza
    assert _firewall({"enable": 1}, host, {"fw_options": {"enable": 1}}, regole=[SSH]) == []
    assert _cerca(_firewall({"enable": 1}, host, {"fw_options": {"enable": 0}}, regole=[SSH]), "SPENTO sull'host di n1")


def test_pxm21_configurazione_predefinita_e_firewall_spento():
    r = _firewall({}, {"fw_options": {}}, {"fw_options": {}})
    assert [x.livello for x in r] == [an.ATTENZIONE] and "spento" in r[0].messaggio


def test_pxm21_la_politica_sta_sul_cluster():
    r = _firewall({"enable": 1, "policy_in": "ACCEPT"}, {"fw_options": {}}, {"fw_options": {}})
    assert len(_cerca(r, "ACCEPT")) == 1 and not _cerca(r, "chiude fuori")


def test_pxm21_come_si_lascia_aperta_la_gestione():
    def fuori(regole=(), host=(), **cl):
        return bool(_cerca(_firewall({"enable": 1}, {"fw_options": {}, "fw_rules": list(host)}, regole=regole, **cl), "chiude fuori"))
    assert fuori()
    assert not fuori([SSH]) and not fuori(host=[SSH])
    assert fuori([{**SSH, "enable": 0}])                                     # spenta
    assert fuori([{**SSH, "type": "out"}])                                   # in uscita
    assert not fuori([{"type": "in", "action": "ACCEPT", "enable": 1}])       # tutto ammesso
    assert not fuori([{"type": "in", "action": "ACCEPT", "dport": "8000:8010", "proto": "tcp"}])
    assert not fuori([{"type": "group", "action": "gestione", "enable": 1}])  # non si sa cosa contiene: si tace
    assert not fuori(fw_ipset=[{"name": "management"}])


def test_pxm22_una_macchina_non_letta_non_riceve_consigli():
    inv = {"cluster": {"not_backed_up": [{"vmid": 7}]},
           "nodi": {"A": {"nodo": {}, "vms": {"7": {"config": None, "status": None, "lista": {"name": "db", "status": "running"}}},
                          "lxc": {"8": {"config": None, "lista": {"name": "ct"}}}}}}
    vm = an.costruisci_vms(inv)[0]
    e = an.Esito()
    an.controlla_generali(vm, inv, e)
    an.controlla_profilo(vm, next(iter(an.PROFILI)), inv, e)
    an.controlla_lxc("8", inv["nodi"]["A"]["lxc"]["8"], inv, e)
    assert vm.nome == "db" and e.agibili() == []
    testi = [r.messaggio for r in e.rilievi]
    assert len(testi) == 3 and sum("non letta" in x for x in testi) == 2 and "Non inclusa" in " ".join(testi)


def test_pxm22_stato_non_letto_non_e_spenta():
    vm = an.VM(vmid="7", nome="x", nodo="A", config={"onboot": "1", "cores": "1", "agent": "1"})
    e = an.Esito()
    an.controlla_generali(vm, {"nodi": {}}, e)
    assert not _cerca(e.rilievi, "Spenta")


def test_pxm22_un_nodo_non_letto_non_e_un_nodo_diverso():
    pieno = {"network": [{"iface": "vmbr0", "type": "bridge", "active": 1}],
             "storage": [{"storage": "ceph", "shared": 1, "content": "images"}],
             "subscription": {"level": "c"}, "apt_update": [{}] * 40,
             "status": {"cpuinfo": {"cpus": 8}, "memory": {"total": 1e9}}}
    muto = {k: None for k in pieno}
    inv = {"cluster": {}, "nodi": {"A": {"nodo": pieno}, "B": {"nodo": muto}}}
    assert _rilievi(an.controlla_coerenza_rete, inv) == []
    assert _rilievi(an.controlla_coerenza_host, inv) == []
    vuoto = {**muto, "network": [], "storage": [], "subscription": {}}
    inv["nodi"]["B"]["nodo"] = vuoto                       # letto, e davvero vuoto: si dice
    assert _cerca(_rilievi(an.controlla_coerenza_rete, inv), "bridge vmbr0")
    assert _cerca(_rilievi(an.controlla_coerenza_host, inv), "ceph")


def _ha(nodi, regole):
    return _rilievi(an.controlla_replica_ha, {
        "ingresso": "n0", "nodi": {"n0": {"nodo": {}}},
        "cluster": {"ha_resources": [{"sid": "vm:1"}], "ha_rules": regole,
                    "status": [{"type": "node", "name": f"n{i}"} for i in range(nodi)]}})


def test_pxm22_i_nodi_si_contano_dal_cluster_e_le_regole_solo_se_lette():
    assert _ha(3, None) == []                              # raccolto un nodo solo, regole HA assenti prima di PVE 9
    assert _cerca(_ha(3, []), "Nessuna regola HA")
    assert _cerca(_ha(2, None), "meno di tre nodi")


def test_pxm22_il_rapporto_dice_che_cosa_non_si_e_letto(tmp_path):
    inv = {"cluster": {}, "errori": ["pvesh /cluster/options non letto"], "nodi": {"A": {"nodo": {}, "errori": ["smartctl"]}}}
    f = tmp_path / "r.md"
    an.scrivi_rilievi_md(f, an.Esito(), inv, {}, [], {})
    t = f.read_text(encoding="utf-8")
    assert "## Dati non raccolti" in t and "- pvesh /cluster/options non letto" in t and "- A: smartctl" in t
    assert "2 letture non riuscite" in t.split("## Legenda")[0]


def _vsphere(quante, totale, **extra):
    vm = {str(i): {"intera": {"name": f"SRV{i}", "disks": {"2000": {"backing": {"vmdk_file": "[D] a.vmdk"}, "capacity": 1024**4}}},
                   "lista": {"name": f"SRV{i}"}} for i in range(quante)}
    return {"host": [{"host": "h"}], "datastore": [{"name": "D", "type": "VMFS"}], "vm": vm, "vm_totali": totale, **extra}


def test_pxm23_un_campione_non_dice_nessuna():
    mig = _carica_migrazione()
    c = mig.precompila(_vsphere(1, 427))["campi"]
    assert c["vm_numero_tb.vm"] == "427"
    assert not {"vm_numero_tb.tb", "sp_snapshot", "sp_rdm"} & set(c)
    c = mig.precompila(_vsphere(2, 2))["campi"]
    assert c["vm_numero_tb.tb"] == "2.0" and c["sp_rdm"] == c["sp_snapshot"] == "Nessuna"
    # un RDM visto si dice anche dal campione, ma l'origine lo dichiara
    d = _vsphere(1, 427)
    d["vm"]["0"]["intera"]["disks"]["2000"]["backing"] = {"type": "PHYSICAL_RDM"}
    p = mig.precompila(d)
    assert p["campi"]["sp_rdm"] == "SRV0" and "1 macchine su 427" in p["origine"]["sp_rdm"]


def test_pxm23_quello_che_non_si_e_letto_resta_una_domanda():
    mig = _carica_migrazione()
    for vuoto in ([], None, {"_errore": "HTTP 500"}):
        c = mig.precompila({**_vsphere(1, 1), "host": vuoto, "datastore": vuoto})["campi"]
        assert not {"esxi_host_numero.numero", "caratteri_speciali_vm", "feat_vsan"} & set(c), vuoto
    c = mig.precompila({**_vsphere(1, 1), "vm_elenco_parziale": True})["campi"]
    assert not {"vm_numero_tb.vm", "sp_rdm"} & set(c)


def test_pxm23_una_macchina_in_errore_non_pesa_zero():
    mig = _carica_migrazione()
    for intera in ({"_errore": "HTTP 503"}, None):
        d = _vsphere(1, 2)
        d["vm"]["9"] = {"intera": intera, "lista": {"name": "ROTTA", "power_state": "POWERED_ON"}}
        m = next(x for x in mig.macchine(d) if x["nome"] == "ROTTA")
        assert "caso ordinario" not in mig.metodo(m)[1] and mig.classe(m)[1] == "da rilevare"
        e = mig.an.Esito()
        mig.controlla(m, e)
        assert len(e.rilievi) == 1 and "non letto" in e.rilievi[0].messaggio
        assert "sp_rdm" not in mig.precompila(d)["campi"]


def test_pxm23_il_raccoglitore_dichiara_gli_errori(monkeypatch):
    import importlib.util as iu
    p = Path(__file__).resolve().parents[1] / "strumenti" / "raccogli-vcenter.py"
    monkeypatch.setitem(sys.modules, "requests", __import__("types").SimpleNamespace(RequestException=Exception))
    monkeypatch.setitem(sys.modules, "urllib3", __import__("types").SimpleNamespace(disable_warnings=lambda: None))
    s = iu.spec_from_file_location("raccogli_vcenter", p)
    m = iu.module_from_spec(s)
    s.loader.exec_module(m)

    class Finto:
        base, chiamate = "https://x", 0

        def get(self, percorso, **k):
            if percorso.endswith("/host"):
                return [{"host": "h1", "name": "uno"}, {"host": "h2", "name": "due"}]
            if percorso.endswith("/vcenter/vm"):
                return [{"vm": "1", "name": "SRV"}, {"vm": "2", "name": "vCLS-1"}] if k["hosts"] == "h1" else {"_errore": "HTTP 500"}
            if percorso.endswith("/vm/1"):
                return {"_errore": "HTTP 503"}
            return {"_errore": "HTTP 403"} if percorso.endswith("/datastore") else []

    d = m.raccogli(Finto(), 0, 1)
    testo = " | ".join(d["errori"])
    assert "datastore" in testo and "due" in testo and "SRV" in testo
    assert d["datastore"] == [] and d["vm_elenco_parziale"] is True and d["vm_servizio"] == 1


# ── prova su un nodo vero (29/12/2026) ──────────────────────────────────────

def test_i_backup_falliti_si_contano_tutti_o_si_dice_fin_dove():
    """La raccolta leggeva 200 giri: su un nodo con 572 in 14 giorni ne riportava 2 falliti invece di 7."""
    assert 'giri("vzdump", 14, LIMITE_GIRI)' in an.COLLECTOR_NODO and "LIMITE_GIRI = 5000" in an.COLLECTOR_NODO
    def con(quanti, **nodo):
        inv = _inv_backup(giri=[{"endtime": ORA - 8 * G + n, "status": "job errors" if n == 0 else "OK"} for n in range(quanti)])
        inv["nodi"]["A"]["nodo"].update(nodo)
        return _cerca(_rilievi(an.controlla_destinazioni_backup, inv), "Backup falliti")[0].messaggio
    assert "negli ultimi 14 giorni: 1 su 201" in con(201, giri_backup_limite=5000)
    assert "negli ultimi 8 giorni" in con(200) and "elenco troncato" in con(200)      # raccolta vecchia, piena
    assert "14 giorni: 1 su 199" in con(199)


def _cluster_a_due(**k):
    return {"ingresso": "A", "nodi": {"A": _nodo(corosync_conf="node { ring0_addr: 10.9.0.1 }")},
            "cluster": {"options": {}, "status": [{"type": "cluster", "name": "c", "quorate": 1},
                                                 {"type": "node", "name": "A", "online": 1}, {"type": "node", "name": "B", "online": 1}]}, **k}


def test_un_nodo_solo_per_scelta_non_e_ssh_fallito():
    r = _rilievi(an.controlla_cluster, _cluster_a_due(tutto_cluster=False))
    assert not _cerca(r, "fallito")
    assert _cerca(r, "un nodo solo")[0].livello == an.INFO and "B" in _cerca(r, "un nodo solo")[0].messaggio
    assert _cerca(_rilievi(an.controlla_cluster, _cluster_a_due(tutto_cluster=True)), "ssh interno al cluster fallito")
    assert '"tutto_cluster": TUTTO_CLUSTER' in an.COLLECTOR_CLUSTER


def test_la_rete_di_migrazione_si_giudica_anche_da_un_nodo_solo():
    assert _cerca(_rilievi(an.controlla_migrazione, _cluster_a_due()), "Nessuna rete di migrazione")
    solo = _cluster_a_due()
    solo["cluster"]["status"] = [{"type": "node", "name": "A", "online": 1}]
    assert _rilievi(an.controlla_migrazione, solo) == []
