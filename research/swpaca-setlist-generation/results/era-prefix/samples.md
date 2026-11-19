# Era-prompted setlists

One draw per model and prompt. Each draw starts with the era and show start. Seed 42 is reset per draw, using PyTorch for the transformer and NumPy for Markov. Temperature 1, repetitions allowed, maximum 40 new entries. Each era is represented in training and test. These draws illustrate the generator.

## 1965-1969

**transformer**

- Set 1 — Ol' Slewfoot → Hard To Handle → Sittin' On Top Of The World → Sittin' On Top Of The World → Mama Tried → Casey Jones → Jam → I Know You Rider → Hard To Handle → See That My Grave Is Kept Clean → In The Midnight Hour

Stopped on the sampled end token.

**context-bigram**

- Set 1 — Hard To Handle → Good Morning Little Schoolgirl → Doin' That Rag → He Was A Friend Of Mine → Dark Star → Cosmic Charlie → And We Bid You Good Night → Saint Stephen → Dark Star Jam → Truck Drivin' Man → Born On The Bayou → Green River → So Many Roads → Corrina → Drums → Good Lovin' → Me And My Uncle → Ramble On Rose → Let It Grow → Not Fade Away → Turn On Your Lovelight

Stopped on the sampled end token.

## 1975-1979

**transformer**

- Set 1 — El Paso → Brown Eyed Women → Little Red Rooster → Tennessee Jed → Mama Tried → Big River → Ramble On Rose → It's All Over Now → Row Jimmy → Looks Like Rain → Don't Ease Me In
- Set 2 — Playing In The Band → Eyes Of The World → Standing On The Moon → Good Lovin'
- Set 3 — Rain

Stopped on the sampled end token.

**context-bigram**

- Set 1 — Shakedown Street → Me And My Uncle → Help On The Way → Slipknot! → Wharf Rat → Althea → Eyes Of The World → Drums → King Solomon's Marbles → Cassidy → Brown Eyed Women → Broken Arrow → Deal → Greatest Story Ever Told → The Promised Land
- Set 2 — Samson And Delilah → High Time → Let It Grow → Drums → Space → I Know You Rider → Lost Sailor → Drums → Peggy O → Mississippi Half Step Uptown Toodeloo → Franklin's Tower

Stopped on the sampled end token.

## 1990-1995

**transformer**

- Set 1 — Feel Like A Stranger → Friend Of The Devil → Walkin' Blues → Loose Lucy → Eternity → Loser → It's All Over Now → Stagger Lee → The Music Never Stopped
- Set 2 — Help On The Way → Slipknot! → Franklin's Tower → Man Smart (Woman Smarter) → Crazy Fingers → Drums → I Need A Miracle → Stella Blue → Sugar Magnolia
- Set 3 — Knockin' On Heaven's Door

Stopped on the sampled end token.

**context-bigram**

- Set 1 — Bertha → Wang Dang Doodle → Althea → Looks Like Rain → Dark Star → Althea → When I Paint My Masterpiece → Bird Song
- Set 2 — Victim Or The Crime → Drums → The Other One → Drums → Space → The Eleven Jam → Never Trust A Woman → One More Saturday Night
- Set 3 — U.S. Blues

Stopped on the sampled end token.
