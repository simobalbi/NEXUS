# Carte della pagina Value Screener: davanti il titolo, dietro la spiegazione.
CARTE_VALUE = [
("COS'È IL VALUE INVESTING", """**Comprare un'azienda per meno di quanto vale.**

Il prezzo è quello che paghi, il valore è quello che ottieni (Buffett). Il mercato nel breve oscilla per paura ed euforia; nel lungo il prezzo tende a seguire gli utili e la cassa che l'azienda produce.

Tre idee reggono tutto:
- **Valore intrinseco:** la cassa futura dell'azienda, riportata a oggi (è il DCF di NEXUS).
- **Margine di sicurezza:** compri solo se il prezzo è molto sotto quel valore, perché la stima può essere sbagliata.
- **Mr. Market:** il mercato è un socio lunatico che ogni giorno ti offre un prezzo. Non devi accettarlo: lo usi quando sbaglia.

**Cosa aggiunge questa pagina rispetto ai libri:** le regole di Graham, Buffett, Lynch e Greenblatt diventano filtri misurabili, applicati in sequenza a migliaia di titoli. Ogni passo si vede nell'imbuto."""),
("COME SI USA IL FILTRO A CASCATA", """**Ogni riga restringe il gruppo uscito dalla riga sopra.**

1. Scegli l'universo: indici, settori, solo titoli comprabili da Fineco.
2. Parti da una strategia pronta oppure da zero.
3. Aggiungi passi:
   - **Filtro:** tiene i titoli che rispettano una condizione (es. PEG < 1).
   - **Tieni i migliori N:** ordina e tiene solo i primi (es. i 5 con P/E più basso).
4. L'imbuto mostra quanti titoli restano a ogni passo.
5. Apri il titolo scelto in NEXUS per l'analisi completa: DCF, qualità degli utili, rischio.

**Attenzione all'ordine:** «PEG < 1 e poi i 5 P/E più bassi» non dà lo stesso risultato di «i 5 P/E più bassi e poi PEG < 1».

Il filtro **non dice cosa comprare**: trova i candidati che meritano lo studio."""),
("TITOLI ESTERI, ADR E FINECO", """**L'analisi si fa sempre sul titolo vero; l'acquisto passa dallo strumento che Fineco offre.**

Un **ADR** (American Depositary Receipt) è un certificato quotato in USA emesso da una banca depositaria (es. Citibank, BNY): la banca detiene le azioni vere nella borsa d'origine e ne emette i certificati. Il prezzo dell'ADR segue l'azione originale convertita in dollari.

Per questo NEXUS:
- usa i **dati della borsa d'origine** (es. SK Hynix su Seul, in won): grafico, bilanci e multipli sono quelli reali;
- indica nella colonna **Come comprarlo** se lo compri *diretto* (borsa coperta da Fineco) o *tramite ADR*;
- segna **Da verificare** i titoli senza uno strumento noto.

**Il file da aggiornare:** `config/adr_map.csv`. Quando vedi su Fineco un nuovo ADR (es. uno appena quotato), aggiungi il ticker USA nella colonna *adr*.

**Rischi propri dell'ADR:** il cambio (guadagni o perdi anche sulla valuta), le commissioni della banca depositaria e, a volte, un rapporto diverso da 1 tra ADR e azioni."""),
("GRAHAM · INVESTITORE DIFENSIVO", """**Dalle regole dell'*Investitore intelligente* (1949, ed. 1973), tradotte in numeri.**

| Regola di Graham | Filtro |
|---|---|
| Azienda grande | capitalizzazione ≥ 2 mld $ |
| Finanze solide | current ratio ≥ 2 |
| Utili sempre positivi | utile per azione minimo > 0 negli anni disponibili |
| Paga dividendi | dividendo > 0 |
| Crescita moderata | crescita utili ≥ 3% annuo |
| Prezzo contenuto | P/E ≤ 15 e P/B ≤ 1,5 |

**Il numero di Graham** è il prezzo massimo che Graham avrebbe pagato: radice di 22,5 × utile per azione × patrimonio per azione (22,5 = P/E 15 × P/B 1,5).

**Limiti oggi:** Graham cercava aziende industriali con molti beni fisici. Le aziende moderne (software, marchi) valgono per beni immateriali che il bilancio non mostra: il P/B le fa sembrare care anche quando non lo sono. Per questo il filtro trova soprattutto banche, industria e utility."""),
("GRAHAM · NET-NET", """**Comprare un'azienda a meno di quanto varrebbe se chiudesse domani.**

**NCAV** (net current asset value) = attivo corrente − tutte le passività. È il valore di cassa, crediti e magazzino dopo aver pagato tutti i debiti; fabbriche e marchi valgono zero.

Se la capitalizzazione è sotto l'NCAV (rapporto ≥ 1), stai comprando la liquidazione a sconto e il resto dell'azienda gratis.

**Perché funzionava:** nessuno vuole questi titoli, sono piccoli, brutti e dimenticati.

**Perché oggi è raro e pericoloso:** quasi solo microcap, spesso in perdita, a volte in paesi con poca tutela degli azionisti. L'azienda può bruciare la cassa prima che il prezzo risalga. Va fatto solo su un portafoglio molto diversificato di tanti titoli, mai su uno solo."""),
("BUFFETT E MUNGER · QUALITÀ A PREZZO GIUSTO", """**Meglio un'azienda splendida a un prezzo giusto che un'azienda mediocre a un prezzo splendido** (Munger).

Buffett ha abbandonato i «mozziconi di sigaro» di Graham per le aziende con un **fossato**: un vantaggio che i concorrenti non possono copiare. In numeri:
- **ROIC medio ≥ 15% e mai sotto il 10%:** l'azienda rende molto sul capitale investito, anno dopo anno;
- **margine lordo ≥ 40%:** ha potere sui prezzi;
- **debito/patrimonio ≤ 0,6:** non dipende dalle banche;
- **crescita utili ≥ 7%:** reinveste bene;
- **rendimento free cash flow ≥ 3%:** il prezzo non è folle.

**Perché il ROIC conta più di tutto:** se un'azienda rende il 20% sul capitale e può reinvestire gli utili allo stesso tasso, il valore si compone da solo. Buffett: nel lungo periodo il rendimento di un'azione si avvicina al rendimento sul capitale dell'azienda.

**Limite:** con 4–5 anni di bilanci gratuiti non si vede un ciclo intero. Il ROIC stabile in anni buoni può crollare in una recessione."""),
("LYNCH · PEG E CRESCITA", """**Peter Lynch (fondo Magellan, +29% annuo 1977–1990): il P/E giusto dipende dalla crescita.**

**PEG** = P/E ÷ crescita annua degli utili (in %). Un'azienda con P/E 20 che cresce del 20% ha PEG 1: prezzo «giusto». Sotto 1 è a sconto rispetto alla sua crescita.

Il filtro tiene crescite tra 10% e 35%: sotto è troppo lenta, sopra difficilmente dura.

**Le categorie di Lynch:** lenti (dividendi), solidi (crescita 10–12%), a crescita rapida (20–25%), ciclici, in ripresa, ricchi di beni nascosti. Il PEG funziona per i solidi e i rapidi, **non** per i ciclici: al picco del ciclo hanno P/E basso e crescita alta, quindi PEG bassissimo proprio quando sono più cari.

**Il tuo esempio** (PEG < 1, poi i 5 P/E più bassi) è un Lynch più severo: tra i titoli a sconto sulla crescita, i più economici in assoluto."""),
("GREENBLATT · FORMULA MAGICA", """**Joel Greenblatt, *Il piccolo libro che batte il mercato* (2005).**

Due classifiche, poi la somma dei ranghi:
- **Rendimento degli utili** = EBIT / EV: quanto guadagni rispetto a quanto paghi l'intera azienda (debito compreso);
- **Rendimento sul capitale** = EBIT / (capitale circolante + immobilizzazioni nette): quanto è buona l'azienda.

Rango più basso = azienda buona **e** economica. Esclusi banche e utility (bilanci non confrontabili).

**Perché funziona (quando funziona):** unisce valore e qualità in modo meccanico, senza opinioni.

**Il limite che Greenblatt stesso ammette:** può sottoperformare per 2–3 anni di fila. Chi molla in quegli anni perde tutto il vantaggio. Serve tenere 20–30 titoli e ribilanciare una volta l'anno."""),
("PIOTROSKI, ALTMAN E I CONTROLLI DI BILANCIO", """**Filtri che servono a evitare le trappole, più che a trovare affari.**

**Piotroski F-score (0–9):** nove domande sì/no sull'ultimo anno rispetto al precedente.
- Redditività: utile positivo, cassa operativa positiva, ROA in crescita, cassa > utile (utili «veri»).
- Solidità: meno debito, più liquidità, nessuna nuova azione emessa.
- Efficienza: margine lordo in crescita, più ricavi per ogni euro di attivo.

8–9 = bilancio in miglioramento; 0–2 = in peggioramento. Piotroski lo usò sui titoli con P/B basso: quelli economici *e* in miglioramento battevano gli altri.

**Altman Z:** stima il rischio di fallimento. Sopra 3 è zona sicura, sotto 1,8 è zona di pericolo. Pensato per aziende industriali: non usarlo su banche e assicurazioni.

**La trappola di valore:** un titolo è spesso economico perché l'attività sta morendo. Questi controlli servono a scartarlo prima di innamorarsi del P/E basso."""),
("FOSSATO E FRAGILITÀ · COME LI STIMA NEXUS", """**Due punteggi 0–100, calcolati confrontando ogni titolo con tutto l'universo. Sono stime, non verità.**

**Punteggio fossato** (alto = vantaggio difendibile):
- ROIC medio e ROIC minimo alti (rende tanto, sempre);
- margine lordo alto e stabile (potere sui prezzi);
- quota alta dei ricavi del proprio settore.

**Concentrazione del settore (HHI)**: somma dei quadrati delle quote, da 0 a 10.000. Sopra 2.500 il settore è concentrato, vicino a un oligopolio; sotto 1.500 è frammentato. Calcolata solo sui titoli dell'universo scaricato, quindi è indicativa.

**Punteggio fragilità** (alto = può essere spazzata via):
- piccola rispetto al leader del suo settore;
- margini operativi in calo;
- ricavi in calo;
- molto debito rispetto all'EBITDA;
- poca ricerca e sviluppo in tecnologia e sanità.

**Il limite onesto:** un fossato vero (marchio, effetto rete, costi di uscita per il cliente) si capisce leggendo l'azienda, non dai numeri. I punteggi ti dicono *dove guardare*, il giudizio resta tuo."""),
("MOMENTUM E VALORE INSIEME", """**Il valore ha un nemico: comprare troppo presto.**

Un titolo economico può restare economico per anni, o scendere ancora. Il **momentum** (rendimento degli ultimi 6–12 mesi) misura se il mercato ha già iniziato a cambiare idea.

Gli studi accademici (Asness, Moskowitz e Pedersen, 2013) trovano che valore e momentum sono **correlati negativamente**: quando uno va male l'altro tende ad andare bene. Unirli rende il portafoglio più stabile.

**Nel filtro:** «Qualità con momentum» tiene aziende buone che il mercato sta già premiando, vicine ai massimi (non oltre il 15% sotto).

**Il compromesso:** con il momentum compri più caro e rinunci al grande sconto dei titoli odiati. Guadagni in tempismo, perdi in margine di sicurezza."""),
("I LIMITI DI QUESTO STRUMENTO", """**Detto chiaramente, perché un selezionatore lo chiederà.**

- **Dati:** fondamentali gratuiti da Yahoo, circa 4–5 anni di bilanci. Possono avere errori e buchi: controlla sempre sul bilancio ufficiale prima di decidere.
- **Istantanea:** i dati sono quelli del giorno del download, non in tempo reale.
- **Settori diversi:** banche, assicurazioni e immobiliari hanno bilanci che non si leggono con P/E, ROIC ed EV/EBIT come un'azienda industriale.
- **Nessun vantaggio garantito:** questi filtri sono pubblici da decenni. Il vantaggio, se c'è, viene dal giudizio sulle aziende e dalla pazienza di tenerle, non dal filtro.
- **Il filtro non sostituisce l'analisi:** il passo dopo è aprire il titolo in NEXUS e passare DCF, qualità degli utili e rischio."""),
]
