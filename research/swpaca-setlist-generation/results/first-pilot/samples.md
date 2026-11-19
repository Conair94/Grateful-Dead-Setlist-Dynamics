# Era-prompted setlists

One draw per model and prompt. Each draw starts with the era and show start. Seed 42 is reset per draw, using PyTorch for the transformer and NumPy for Markov. Temperature 1, repetitions allowed, maximum 40 new entries. Earlier-era draws are demonstrations pending an era-stratified evaluation.

## 1965-1969

**transformer**

- Set 1 — Morning Dew → It Hurts Me Too → Viola Lee Blues → High Time → High Time → Shelter From The Storm → And We Bid You Good Night

Stopped on the sampled end token.

**context-bigram**

- Set 1 — Hard To Handle → Good Morning Little Schoolgirl → Doin' That Rag → He Was A Friend Of Mine

Stopped on the sampled end token.

## 1975-1979

**transformer**

- Set 1 — The Promised Land → Franklin's Tower → El Paso → Cassidy → Loser → Greatest Story Ever Told → Greatest Story Ever Told → Ramble On Rose → Let It Grow
- Set 2 — Scarlet Begonias → Fire On The Mountain → Terrapin Station → Playing In The Band → Drums → Casey Jones
- Set 3 — U.S. Blues

Stopped on the sampled end token.

**context-bigram**

- Set 1 — Shakedown Street → Me And My Uncle → Terrapin Station → Drums → King Solomon's Marbles → The Seven → Bertha → One More Saturday Night
- Set 2 — Samson And Delilah → Friend Of The Devil → The Wheel → Samson And Delilah → Eyes Of The World → Drums → Not Fade Away → Stella Blue → I Need A Miracle → Bertha → Cassidy → Let It Grow → Don't Ease Me In → Lost Sailor → Eyes Of The World → One More Saturday Night
- Set 3 — One More Saturday Night
- Set 4 — Johnny B. Goode → And We Bid You Good Night → Looks Like Rain → Stagger Lee → Brown Eyed Women → Cassidy → Me And My Uncle → The Music Never Stopped
- Set 5 — Mexicali Blues → Werewolves Of London → Last Lonely Eagle

Stopped on the 40-entry cap.

## 1990-1995

**transformer**

- Set 1 — Iko Iko → Franklin's Tower → El Paso → Cassidy → Loser → Shelter From The Storm → Don't Ease Me In
- Set 2 — China Cat Sunflower → I Know You Rider → Spoonful → Drums → Cosmic Charlie → Playing In The Band → Playing In The Band (reprise) → Casey Jones
- Set 3 — U.S. Blues

Stopped on the sampled end token.

**context-bigram**

- Set 1 — Stella Blue → Around And Around → Far From Me → All Along The Watchtower

Stopped on the sampled end token.
