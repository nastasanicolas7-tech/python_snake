# 🐍 Snake Deluxe

Versione potenziata al massimo del piccolo Snake in pygame originale (`snake_original.py`), riscritta in un **singolo file pronto da eseguire**: `snake_deluxe.py`.

## Avvio

```bash
pip install pygame
python snake_deluxe.py
```

Nessun asset esterno: grafica, effetti e suoni sono generati al volo dal codice.

## Comandi

| Tasto | Azione |
| --- | --- |
| Frecce / WASD | Movimento |
| INVIO | Conferma / rigioca |
| P o ESC | Pausa (ESC: torna al menu da pausa) |
| R | Rigioca subito |
| M | Audio on/off |
| Q | Menu principale (da pausa) |

## Cosa c'è rispetto all'originale

**Gioco**
- Movimento **fluido** con interpolazione tra le celle (niente scatti da blocco a blocco)
- Coda di input fino a 3 direzioni: i comandi rapidi non si perdono mai
- **Combo moltiplicatore**: mangia più mele ravvicinate per punti fino a x5 (il serpente diventa arcobaleno da combo 4)
- **Mele dorate** a tempo (50 punti, +2 lunghezza, lampeggiano prima di sparire)
- **Power-up** che compaiono sul campo: `S` tempo lento, `G` fantasma (attraversi muri e corpo), `2x` doppi punti, `-` rimpicciolisci
- **Livelli** ogni 5 mele: velocità crescente e, da difficoltà MEDIA in su, **ostacoli** sul campo
- **Modalità** CLASSICA (muri letali) o WRAP (bordi attraversabili), **difficoltà** FACILE/MEDIO/DIFFICILE
- Vittoria "perfetta" se riempi l'intera griglia

**Presentazione**
- Menu animato con serpente demo che gioca da solo sullo sfondo e titolo arcobaleno
- Serpente con gradiente, testa con occhi che seguono la direzione
- Particelle, popup di punteggio, screen shake, flash, vignettatura, griglia e sfondo a scacchi
- HUD con punteggio animato, record, livello, combo e barre dei power-up attivi
- Schermata game over con statistiche e **medaglie** (bronzo 50+, argento 150+, oro 300+)
- **Record e statistiche** salvati in `snake_deluxe_save.json`

**Audio**
- Effetti e musica di sottofondo **generati proceduralmente** (onde, square, saw, noise) — nessun file audio
- Tutto l'audio è opzionale: il gioco funziona anche senza scheda sonora

## Anteprime

![Menu](preview/shot_menu.png)
![Gioco](preview/shot_play.png)
![Game over](preview/shot_gameover.png)

## Struttura

```
snake-deluxe/
├── snake_deluxe.py      il gioco completo (singolo file)
├── snake_original.py    il progetto originale di partenza
├── smoke_test.py        test headless: menu, partita, combo, morte, power-up, wrap
├── make_screens.py      genera le anteprime in preview/
└── preview/             screenshot del menu, del gioco e del game over
```

## Verifica

```bash
python smoke_test.py   # deve stampare: SMOKE OK
```
