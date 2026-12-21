# drift

A space game. This project was made for Hack club Terra, which's theme this week was **FAR, FAR AWAY** and what fits better than a game in space.
_Fly as far away as you can from your spawn!_

## Quickstart

Download the Executable from the latest [Release](../../releases/latest). Run with ```./drift```. **Linux only**.

## Controls

| Key | Action |
| --- | --- |
| <- / A | Spin counter-clockwise |
| -> / D | Spin clockwise |
| Space | Boost (use energy) |
| Down / s | Brake |
| P | Pause / resume |
| R | Restart |
| Esc | Quit |

### Movement

- Boosting pushes the ship in the direction its nose points.
- Friction is almost 0
- Spin has momentum too.

### Energy

- Boosting drains energy bar in the tpo left.
- Energy recharges slowly.
- If meter hits 0, you become exhaused which means you can't boost until bar returns to blue color.

### Scoring

- Distance travelled counts as kilometers. (Top right)
- Bonus points are added on top.
- Best score is saved between runs.

### Grazing and combos

If you barely dodge a Asteroid, you get bonus points and a combo multiplier.

### Hazards

| Hazard | Details |
| --- | --- |
| Asteroids | Slow, big rocks. They spawn faster the higher your score is. |
| Comets | Fast and small. The aim towards you and start appearing after a few kilometers |
| Asteroid waves | Every 1200 km, a ring of rocks flies towards you. |

They all kill you instantly.

### Pickups and gates

| Item | Effect |
| --- | --- |
| Green diamond | Refills 40 energy |
| Gold hexagon | Shield that blocks on death |
| Blue gate | Fly through to get bonus points and energy |

Pickups get pulled towards you slightly.
