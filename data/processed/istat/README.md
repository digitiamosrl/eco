# Dati ISTAT ed Eurostat per le personas

Solo percentuali aggregate: nessun dato personale.

## `ai_imprese.json`

Quota di imprese italiane con almeno 10 addetti che usano almeno una tecnologia di intelligenza
artificiale, per classe di addetti e per settore (codici NACE). Anno più recente disponibile.

- **Fonte:** ISTAT, rilevazione «Imprese e ICT», pubblicata da Eurostat nei dataset `isoc_eb_ai`
  (per dimensione) e `isoc_eb_ain2` (per settore). Gli stessi valori sono nelle
  [tavole ISTAT 2025](https://www.istat.it/wp-content/uploads/2025/12/Tavole-ICT-imprese_2025.xlsx),
  tavola 9a.
- **Licenza:** riuso libero con citazione della fonte (Eurostat); CC BY 4.0 (ISTAT).
- **Si rigenera** da `backend/` con `python -m scripts.build_istat`, che interroga l'API di
  Eurostat con due sole richieste.
- **Come si usa:** `backend/app/personas/ai_use.py` ne ricava la probabilità che l'azienda di una
  persona usi già l'IA, per dimensione e settore; `generate_personas` la usa per campionare.

### Limiti

- Misura le **imprese** che usano l'IA, non l'atteggiamento della persona. L'atteggiamento
  (entusiasta, scettica…) resta un'ipotesi, condizionata a questo dato.
- Le imprese sotto i 10 addetti non sono rilevate: le micro prendono il dato delle piccole, che
  probabilmente le sovrastima.
- Dimensione e settore non sono incrociati: si combinano con un'approssimazione (logit).
- Finanza, istruzione, sanità e pubblica amministrazione non sono rilevate: prendono il totale.
