# Ipotesi e punti aperti sul pool di personas

Il pool si genera con `python -m scripts.generate_personas` (da `backend/`) a partire da
`data/processed/linkedin_audience.json`, cioè dagli export Analytics della pagina LinkedIn
(follower e visitatori, pesati allo stesso modo), e da `data/processed/istat/` per l'uso dell'IA.
`personas.json` è il pool attivo, generato prima dei dati ISTAT; `personas-dati.json` è il pool
nuovo, da confrontare con il panel umano prima di sostituirlo.

## Ipotesi, non dati (da sostituire)

- **Uso dell'IA in azienda: dato, non ipotesi.** Dalla rilevazione ISTAT «Imprese e ICT»
  (`data/processed/istat/ai_imprese.json`): la probabilità dipende da dimensione e settore, per
  esempio 87% per un'informatica grande, 13% per una manifatturiera piccola. Misura l'azienda,
  non la persona. Limiti in `data/processed/istat/README.md`.
- **Atteggiamento verso l'AI.** Ipotesi, ma condizionata al dato: chi lavora in un'azienda che
  usa già l'IA è più spesso curioso o entusiasta (`AI_ATTITUDE_BY_USE` in
  `backend/app/personas/audience.py`). Nessuna fonte ufficiale italiana misura l'atteggiamento.
- **Uso di LinkedIn.** Ancora un'ipotesi dichiarata in `HYPOTHESES`: l'export non lo contiene.
  Solo un'indicazione: i commenti mediani sono 0, quindi prevalgono i lettori passivi.
  **Da sostituire** con una stima dalle analytics della pagina (issue #37, punto 4).
- **Nessuna distribuzione congiunta.** LinkedIn dà una distribuzione per attributo: seniority,
  dimensione, funzione, settore e regione sono accoppiati a caso. Una sola regola di coerenza:
  titolari e soci non guidano grandi aziende.
- **Dimensione aziendale.** Soglie europee; il bucket 201-500 sta a cavallo di 250 e va in "grande".
- **Solo Italia.** Le località estere (circa 15% del pubblico) sono escluse.
- **Descrizioni.** Le scrive `PERSONA_MODEL`: con i modelli gratuiti restano refusi occasionali.

## Da decidere con Fabio

- Il README parla di "decision maker di PMI"; il pubblico reale è per il 40% in grandi aziende e per
  il 73% senza ruolo di responsabilità. Il pool riproduce il pubblico, non il segmento del README.
- Aggiunto `grande` a `company_size` in `shared/schemas/persona.schema.json` (contratto condiviso).
- Fidelity score nel report (PR #6): serve un campo nello schema, da decidere insieme.

## Non verificato

- Il report con `google/gemma-4-31b-it:free` (limitato dal provider). Il confronto tra modelli ha
  prodotto dati solo per Minimax: gli altri sono bloccati da limite giornaliero o policy dei dati.
- Il pool non è stato confrontato con l'engagement reale (prova di valore, A6): servono testo e
  immagine dei post pubblicati, l'export ha solo titolo e link.
