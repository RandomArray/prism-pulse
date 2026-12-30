# Prism Pulse

Prism Pulse is a standalone, MilkDrop-inspired music visualizer for Windows.
Mix 108 audio-reactive scenes with 12 transition styles using the keyboard,
a MIDI controller, or automatic changes timed to the music. Trigger each scene's
abilities, bend it through a rack of lenses and looks, or fuse two live scenes.

![A gallery inside its own painting, impossible triangles, a vase that is two faces, a picture hidden in beads, discs that seem to turn and swelling op art](preview/Optical-Illusions.png)

![A hall with three gravities, an impossible staircase, a two-sided spiral stair and a house where every wall is a floor](preview/Impossible-Stairs.png)

![A sandstone canyon, flooded terraces, a living eye, a fusion reactor and forms made of stardust](preview/Canyon-Iris-and-Stardust.png)

![A starlit salt flat, a horseshoe of waterfalls, a galaxy in an hourglass, endless stairs and a living network](preview/Salt-Falls-and-Stairs.png)

![Neon tubes shaped into a tesseract, a lotus on a night pond and marbled wet paint](preview/Neon-Lotus-and-Paint.png)

![A polished fractal shell, liquid metal in a chapel and moon jellyfish](preview/Shell-Metal-and-Jellyfish.png)

![Tumbling blocks in sunlit dust, a whale full of stars and a concert stage](preview/Star-Whale-and-Stage.png)

![A sea under a ringed planet, a wormhole, a glowworm cave and a kaleidoscope of gems](preview/Early-Scenes-Reborn.png)

![Weathered slabs in a desert at dusk and a glass block with a burning core](preview/Glass-and-Dunes.png)

![A breaking wave, a storm canyon, a fjord under the aurora, a spiral galaxy and a moonlit meadow](preview/Sharper-Classics.png)

![A world turtle, a phoenix, a brass orrery, a Dyson swarm and electron clouds](preview/Myth-and-Matter.png)

![A ghost ship, a magnetar, a fractal citadel, a night train and walking colossi](preview/Giants-and-Ghosts.png)

![A cloud dragon, a sunken city, a total eclipse, a sphere cathedral, a rocket and the trench run](preview/Sky-and-Legend.png)

![A battlecruiser, a battle moon, a trench run, a mothership, a saucer over a farm and alien visitors](preview/Visitors-and-Warships.png)

![Earth from orbit, a path of shrine gates, a diamond, the Hopf fibration, a supercell and city lights](preview/Deep-Wonders.png)

![Inside a breaking wave, a crystal cave, star pillars, a record groove, a kelp forest and the lighthouse](preview/Far-Horizons.png)

![A ringed planet, a volcano, a koi pond, hot-air balloons and a snowflake](preview/Earth-and-Sky.png)

![An eclipse, a rose window, the world tree, a rainy city and a paper valley](preview/Light-and-Legend.png)

![The tesseract: one home library repeated through time](preview/Tesseract.png)

![The bubble universe, cylinder world, lighthouse, spiral gallery and singing sand](preview/Wonders.png)

![Neurons, the 120-cell, the infinite library, the clockwork canyon and the murmuration](preview/Impossible-Places.png)

![The fractal, labyrinth and hyperbolic scenes with three of the aircraft](preview/Fractals-and-Fleet.png)

![Nine more scenes, including Event Horizon, Genesis and Star Whale](preview/New-Worlds.png)

![Six Prism Pulse scenes, including Neon City, River Run and Sky Islands](preview/Worlds.png)

[3D worlds](preview/Prism-Pulse.mp4) · [Live transitions](preview/Groove-Mix.mp4) · [Three ocean and metal scenes](preview/New-Scenes.mp4)

The previews are silent. For live visuals, play music in another app. Prism
Pulse analyzes the default Windows playback device locally through WASAPI
loopback. It leaves playback alone and never saves or uploads the audio.

## Run from PowerShell

Requires Python 3.12, Windows, and an OpenGL 3.3-capable GPU/driver.

```powershell
git clone https://github.com/RandomArray/prism-pulse.git
Set-Location prism-pulse
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python main.py
```

Prism Pulse opens fullscreen with the HUD and meters hidden. Press **?**
(Shift + /) for the keyboard controls. Press **?** again or **Esc** to close help.
Use **H** for the HUD and **M** for the live meters. They toggle independently.
Use `--windowed` for a resizable preview or `--display 1` for the second display.
Use `--demo` to try the graphics and beat tracker without playing any sound.
`--seed 42` repeats the generated scene sequence. If you change playback
devices while running, restart Prism Pulse to capture the new default.

### Live audio check

Start with `--monitor` or press **M**. Tempo and pitch bars show confidence.
Kick, snare and hi-hat bars follow attacks. Sub measures sustained energy
around 24–65 Hz. A dash means the tempo or pitch estimate is uncertain.
These are estimates from the mix and can respond to overlapping instruments.

If the speaker feed loses deep bass, use the optional Windows app input.
For Chrome, run the following in the project environment while music plays.

```powershell
.\.venv\Scripts\python -m pip install proc-tap==1.1.1
$browser = Get-Process -Name chrome | Where-Object MainWindowTitle | Select-Object -First 1
.\.venv\Scripts\python main.py --audio-pid $browser.Id
```

This listens to the browser process tree, including other playing tabs.
After restarting Chrome, look up its new process ID before launching again.

## Keyboard controls

| Key | Action |
| --- | --- |
| Tab | Open the scene browser: type to search, move with the arrows or mouse, and press Enter or click to play. F2 or a right-click marks a favorite; F3 shows only favorites |
| Left / Right | Browse the preset cue without changing the output |
| Enter | Take the cue on the next bar downbeat, or immediately with no tempo lock |
| P | Take the cue at the start of the next predicted phrase (next bar if phrases aren't learned yet) |
| Space | Take the cue immediately, or shuffle to another preset. With favorites marked, shuffling and automatic changes stay among them |
| A | Toggle automatic preset changes |
| T | Cycle transition styles for the next take, starting with Auto, Fade and Morph |
| B | Blackout toggle; audio, animations, and cueing keep running |
| 1-4, then - / = | Select and adjust a preset macro |
| F5 | Reload the current preset's code; keep the old version if the new one fails to load |
| ? | Open or close keyboard help. Esc also closes help |
| H | Toggle the performance HUD |
| M | Toggle live audio meters |
| F11 | Switch between fullscreen and a resizable window |
| G | Toggle reduced motion and disable feedback trails and beat pulses |
| Esc / Q | Quit |

### Abilities, effects and fusion

| Key | Action |
| --- | --- |
| 5 / 6 / 7 | Trigger the scene's three abilities. Tap for a burst or hold to sustain |
| Y | Toggle automatic abilities, which fire on phrase starts or every 16 beats |
| X / Z | Next lens / next look. Hold Shift to go back |
| Up / Down | Raise or lower the lens amount |
| J | Fuse the cued scene (or a random one) with the current scene; press again to separate |
| K | Cycle fusion styles |
| N | Toggle wild mode, which changes lenses, looks and fusions with the music |
| Backspace | Clear the lens, look, fusion and wild mode |
| U / I | Save this moment / recall the next saved moment |
| F12 | Save a PNG of the current picture to `captures` |

The HUD names the current abilities and effects. With the HUD hidden, a short
notice confirms each action unless you started with `--clean`.

- **Abilities**: every preset has its own three, listed below. The generated
  worlds, and your own presets if they list none, use Shockwave, Starburst and
  Time Surge.
- **Lenses**: mirror, kaleido, droste, planet, liquid, crystal, slices and prism.
- **Looks**: ember, abyss, noir, acid, hologram, etching and dream.
- **Fusion styles**: screen, veil, refract, orbit and invert. Both scenes keep
  animating, so a fusion costs about as much as drawing both.
- **Moments** store the scene, seed, macros, effects and fusion in `moments.json`.
  Animated scenes return to the same design, not to the same frame.

**Photosensitivity warning:** The visualizer uses bright colors, motion, and
rapid changes. `--gentle` starts with reduced motion and no feedback trails or
beat pulses, but is not a guarantee against photosensitive reactions.

## Fly the worlds

Try a silent, repeatable flight through the laser arena.

```powershell
.\.venv\Scripts\python main.py --demo --windowed --preset laser-foundry --seed 42 --clean --hold
```

| World | What to watch for |
| --- | --- |
| `laser-foundry` | Fly a figure eight through 112 sweeping beams, past a suspended gyroscope and walls of spectrum LEDs. |
| `neon-city` | Fly under skybridges past neon venue signs with trim that follows the hi-hats. |
| `river-run` | Skim rippling reflections, crystal banks and glowing faults in a shadowed canyon. |
| `sky-islands` | Bank through gates among forested basalt islands above a moving cloud deck. |
| `gateway-run` | Race past glass spires and segmented portals under a ringed planet on a hand-built course. |
| `genesis` | Explore a new, named planet on every take, with its own terrain, sea, sky, plant life and landmark. |

An aircraft and two wingmen lead the way through every world. They fly wide in
the open and fall into line where the course is tight. Each new world picks one
of five craft: the **Falcon** interceptor, the rippling **Manta**, the
wing-beating **Dragonfly**, the twin-turbine **Comet** or the ring-winged
**Halo**. Press **L** to change it. The Swing macro rocks the aircraft with the
music while the camera stays level.

World abilities are **Quake**, **Skyfire** (aurora and meteors) and **Hyperdrive**.

Press **C** to cut to another shot or **V** to toggle the automatic director.
**R** rerolls the active preset. A fixed world such as Gateway Run keeps its
course. Worlds use the four macros for speed, swing, hue and glow.
In Prism Worlds they control object scale, swing, hue and glow.

| World camera controls | Action |
| --- | --- |
| F or right mouse drag | Enter free flight. Drag to look around. F or Esc returns to the track. |
| W A S D, Q / E, Shift | Move, descend / ascend, boost while flying |
| [ / ] or mouse wheel | Change field of view |
| Comma, period, slash | Slow down, speed up and reverse on the track |
| Page Up / Page Down | Raise or lower the camera |
| 9 / 0 | Roll left or right |
| Home | Restore camera settings and return to the track |
| L | Change the aircraft |

## Live setup

```powershell
.\.venv\Scripts\python main.py --list-presets
.\.venv\Scripts\python main.py --demo --windowed --preset hypercube --hold
.\.venv\Scripts\python main.py --display 1 --preset glass-reactor --clean --hold --transition 0.8
```

Scene names and BPM appear only in the optional overlays. Use `--hud` and
`--monitor` to start with either or both visible. `--clean` keeps both hidden.
`--hold` leaves changes
to the performer. The default mix takes about two beats (0.68-1.6 seconds)
or 1.15 seconds without a tempo lock. Set `--transition 0` to hard-cut, or
`--transition 1.5` for a fixed duration.
`--render-scale 0.75` renders presets at a lower internal resolution for
slower GPUs. Prism Pulse also lowers the resolution on its own when a scene
can't hold its frame rate. Use `--full-quality` to turn that off.
`--wild` starts in wild mode and `--no-auto-abilities` leaves abilities to you.
Use `--list-midi` to locate a device and `--midi ID` to enable it. On any MIDI
channel, note-on numbers **60-66** map to left, right, bar cue, take now,
blackout, auto, and phrase cue. **CC 1-4** are absolute macro values. Notes **67-70** step the camera,
toggle the director, reroll and toggle free flight. Note **71** cycles mix styles. **CC 5-8** adjust field of
view, speed, camera height and roll. Notes **72-74** play the three abilities
and hold them until note-off. Notes **75-79** cycle lenses, cycle looks, fuse,
cycle fusion styles and toggle wild mode. **CC 9** sets the lens amount. A set can
be performed with either the keyboard or the MIDI input.

## Mixing scenes

[Watch the silent transition demo](preview/Groove-Mix.mp4) or start with
`--demo --preset prism-worlds --hold` and press **R** to move the meshes
between layouts. Press **Space** to take a different preset. The outgoing
preset continues to animate at reduced resolution during a blend. A second
take mid-blend starts with the last visible composite.

Auto weighs the two scenes, current musical accents and phrase position,
and skips the four most recent automatic effects. Choose a favorite using
**T**, MIDI note **71** or `--transition-style morph`. The available styles
are `auto`, `fade`, `morph`, `iris`, `ribbon`, `prism`, `vortex`, `curtain`,
`luma`, `wave`, `shards`, `spiral` and `weave`. Morph bends the two images
using their contours. For Prism Worlds rerolls, Auto and Morph interpolate
the actual 3D layouts. Gentle mode uses a plain fade.

## Included presets

[Watch the first versions of Tidal Orbit, Aurelia Drift and Mercury Choir](preview/New-Scenes.mp4)
in a 24-second silent preview. All three have been rebuilt since.
Press **H** to see the cue, use **Left / Right** to browse and press
**Space** to take the scene. Press **A** to pause automatic changes.

Abilities are in parentheses, in the order of keys **5**, **6** and **7**.

- **Event Horizon** (`event-horizon`): free fall toward a black hole. Light rays
  bend around it, so the far side of the disk arches over the shadow. Hot gas
  orbits faster near the center, brightens on the approaching side and reddens
  as it recedes. The camera glides in on one smooth path, crosses the horizon,
  then begins a new approach. Music only touches the light: each frequency warms
  its own orbit, kicks send soft echoes across the disk and highs stir the stars.
  (Polar Jets, Star Feast, Plunge)
- **Salt Mirror** (`salt-mirror`): a traveler with a lantern stands on a flooded
  salt flat that reflects the whole Milky Way. Kicks send ripples from their
  feet. (Star Fall, Galaxy Rise, Dawn)
- **Great Falls** (`great-falls`): a horseshoe of waterfalls thunders into a
  green gorge full of spray. (Double Rainbow, Deep Freeze, Moonlight)
- **Cosmic Hourglass** (`cosmic-hourglass`): a galaxy drains through the neck of
  an hourglass, star by star, into a hill of light.
  (Turn the Glass, Stop Time, Supernova)
- **Endless Stairs** (`endless-stairs`): stone bridges and stairs repeat in every
  direction, and robed walkers climb them each by their own gravity.
  (Turn Gravity, Festival Lights, Fold Space)
- **Living Network** (`living-network`): 262,144 simulated creatures in two
  colonies follow each other's trails and grow glowing roads that never settle.
  (Feast, Scatter, Deep Pulse)
- **Slot Canyon** (`slot-canyon`): a walk between sandstone walls carved like
  silk, where dust drifts through the sunbeams. (Noon Sun, Flash Flood, Starlight)
- **Sky Terraces** (`sky-terraces`): a slow flight over flooded rice terraces at
  sunrise, with mist in the valleys. (Green Season, Lantern Night, Sea of Clouds)
- **The Iris** (`the-iris`): a living eye, close enough to see every fiber. The
  pupil opens gently with the bass. (Cosmos Within, Wildfire, Cat's Eye)
- **Tokamak** (`tokamak`): fly round the inside of a fusion reactor, beside a
  ring of plasma held by magnets. (Ignition, Field Lines, Disruption)
- **Stardust Forms** (`stardust-forms`): 320,000 grains of light gather into a
  tree, a butterfly, a helix, a galaxy, a ribbon, a heart and a ringed planet.
  (Shatter, Quick Change, Light Trails)
- **Three Gravities** (`three-gravities`): a sunlit hall inspired by M. C.
  Escher's *Relativity*, where one walker's wall is another's floor. Music climbs
  the steps as light. (Pencil Sketch, Tumble, Lamplight)
- **Endless Ascent** (`endless-ascent`): hooded walkers climb an impossible
  staircase that always goes up and always meets itself, from every side.
  (Show the Trick, Lantern March, Sea of Clouds)
- **Both Sides** (`both-sides`): an endless spiral stair, walked on from above and
  from below. (Flip Gravity, Candlelight, Long Fall)
- **Every Wall a Floor** (`every-floor`): a house without end where all six sides
  of every room are floors, and someone lives on each.
  (Tumble, Weightless, Lights Out)
- **Picture Within** (`picture-within`): zoom for ever into a painting of the
  gallery it hangs in. *Spiral* winds all the frames into one.
  (Spiral, Way Out, Night Visit)
- **Impossible Triangle** (`impossible-triangle`): impossible triangles inside
  impossible triangles, still joined however they turn. (Show the Trick, Neon, Rush)
- **Vase or Faces** (`vase-or-faces`): a marble vase, or two faces about to speak.
  The light decides which. (Two Faces, Conversation, Golden Cracks)
- **Hidden Pictures** (`hidden-pictures`): 46,000 beads drift as a shapeless cloud
  until you see them from the right side. (Scatter, Gold Leaf, Hurry)
- **Nothing Moves** (`nothing-moves`): rings of colored tiles that seem to turn by
  themselves. Look straight at one and it stops. (Truly Turn, New Colors, Tunnel)
- **Op Art** (`op-art`): a flat grid of circles and squares swells into spheres.
  (Black and White, Rolling Sea, Whirl)
- **World Turtle** (`world-turtle`): a star turtle swims through a nebula with
  a whole world on its back: islands, a sea that pours over the edge, and a
  small sun and moon. Notes light the seams of its shell. *Living Shell* fills
  the plates with stars, *Meteor Shower* streaks past, and *Nightfall* puts out
  the sun so the towns can shine.
- **Phoenix** (`phoenix`): a bird of fire flies over a plain of ash and lava,
  with notes running along its feathers. *Rebirth* rolls spheres of flame from
  its heart, *Blue Flame* burns hotter, and *Ember Storm* fills the air.
- **Orrery** (`orrery`): brass planets turn around a lamp in an old domed
  observatory and throw long shadows over a marble floor. *Alignment* gathers
  the planets in one line, *Open Dome* reveals the night sky, and *Comet* sends
  one sailing round the room.
- **Dyson Swarm** (`dyson-swarm`): three shells of mirrors circle a star, and
  its light blazes through the gaps. *Full Harvest* beams the power away,
  *Open Shell* parts the mirrors, and *Solar Storm* stirs the star.
- **Electron Clouds** (`electron-clouds`): the real wave functions of hydrogen,
  turning slowly from one state into the next. *Superposition* mixes four at
  once, *Measure* breaks the cloud into points, and *Excite* sends in photons.
- **Colossi** (`colossi`): walking machines taller than towers stride out of the
  morning mist. (Searchlights, Heat Ray, War Horn)
- **Night Train** (`night-train`): a steam express crosses a stone viaduct above
  a valley of fog. (Full Steam, Northern Lights, Snowfall)
- **Ghost Ship** (`ghost-ship`): a tattered galleon sails a moonlit sea that
  glows in its wake. (Spectral Sails, Lightning, Kraken)
- **Fractal Citadel** (`fractal-citadel`): on a floating rock, every tower grows
  four smaller towers. (City Lights, Molten Heart, Unfold)
- **Magnetar** (`magnetar`): a dead star spins inside the glowing loops of its
  magnetic field. (Twin Beams, Starquake, Magnetic Storm)
- **Cloud Dragon** (`cloud-dragon`): a dragon as long as a river chases a
  burning pearl through evening clouds. Its legs paddle through the air, and
  its head turns to look around as it flies. (Dragon Fire, Thunderstorm, Golden Scales)
- **Sunken City** (`sunken-city`): a marble temple on the sea floor, with a
  crystal that still glows inside. (Reawaken, Leviathan, Bubble Storm)
- **Total Eclipse** (`total-eclipse`): the sun's corona fills the sky above a
  ring of standing stones. (Diamond Ring, Solar Flares, Runes)
- **Sphere Cathedral** (`sphere-cathedral`): spheres packed inside spheres
  without end, in marble and gold. (Gold Leaf, Ember Core, Breathing)
- **Ascent** (`ascent`): a rocket climbs through the clouds toward the dark.
  (Full Thrust, Stage Separation, Edge of Space)
- **First Contact** (`first-contact`): a mothership as wide as a city plays your
  music on its light panels. (Light Speech, Open the Gate, Scout Ships)
- **Night Visit** (`night-visit`): a flying saucer hangs over a sleeping farm,
  with its beam on the corn and one surprised cow. (Abduction, Crop Circles,
  More Saucers)
- **The Visitors** (`the-visitors`): five tall aliens wait in the mist before
  their open ship. (Greeting, Telepathy, Starry Skin)
- **Battlecruiser** (`battlecruiser`): a kilometers-long flagship and her escorts
  pass a ringed world. (Main Battery, Shields, Jump)
- **Battle Moon** (`battle-moon`): an armored station the size of a moon, with a
  great dish that focuses its beam. (Great Beam, Fleet, Open Hull)
- **Trench Run** (`trench-run`): low and fast down a canyon of machinery on the
  station's surface. (Turbolasers, Wingmen, Afterburner)
- **Blue Planet** (`blue-planet`): orbit a living planet through day, sunset,
  city lights and aurora. (Aurora Storm, Meteor Shower, City Pulse)
- **Thousand Gates** (`thousand-gates`): a night walk through vermilion shrine
  gates, over wet stone and past lanterns. (Petal Storm, Fox Fire, Daybreak)
- **Brilliant Cut** (`brilliant-cut`): a diamond with light traced through its
  73 planes until it escapes as color. (Prism Burst, Ruby Heart, Diamond Rain)
- **Hopf Fibration** (`hopf-fibration`): a four-dimensional sphere combed into
  circles, every one linked with every other. (Through Infinity, Currents, One
  Torus)
- **Supercell** (`supercell`): a rotating storm hangs over the plains at sunset.
  (Tornado, Sky Lightning, Golden Hour)
- **Barrel Wave** (`barrel-wave`): ride inside a breaking wave. Daylight glows
  through the falling lip, and foam drifts over the water toward the sun. (Close the Barrel, Whitewater, Night Glow)
- **Crystal Cave** (`crystal-cave`): drift between crystal beams as big as tree
  trunks, lit by wandering lamps. (Inner Fire, Resonance, Flood of Light)
- **Star Pillars** (`star-pillars`): towering clouds of dust in a nebula, carved
  by the light of newborn stars. (Star Birth, Stellar Wind, Supernova)
- **Record Groove** (`record-groove`): follow the needle down the groove of a
  record while the music is cut into its walls. (Needle Sparks, Laser Read,
  Color Pressing)
- **Kelp Forest** (`kelp-forest`): sunbeams and shoals of fish in an undersea
  forest. (Silver Shoal, Sun Shafts, Living Light)
- **Ringed Giant** (`ringed-giant`): skim the icy rings of a gas giant and sink
  through them to the other side. (Aurora Crown, Ring Waves, Comet Rain)
- **Volcano Night** (`volcano-night`): lava rivers run down an island volcano
  into a dark sea. (Eruption, Ash Lightning, Lava Flood)
- **Koi Pond** (`koi-pond`): koi glide between lotus leaves over sunlit
  pebbles. (Raindrops, Koi Dance, Lotus Bloom)
- **Balloon Dawn** (`balloon-dawn`): drift with hot-air balloons over misty
  valleys. (All Burners, Balloon Fiesta, Night Glow)
- **Ice Crystal** (`ice-crystal`): a snowflake grows under a macro lens. Every
  seed is a new design. (Grow Again, Rainbow Fire, Snowfall)
- **Living Sun** (`living-sun`): close orbit around a boiling star with
  sunspots, magnetic loops and a feathery corona. (Solar Flare, Magnetic Storm,
  Total Eclipse)
- **Rose Window** (`rose-window`): stained glass pours colored light down a
  cathedral and across its marble floor. (Turn the Rose, Sunburst, Thousand
  Candles)
- **World Tree** (`world-tree`): a glowing tree on a mirror-still lake. Every
  seed grows a different tree. (Turn the Season, Great Gust, Awakening)
- **Rainy Window** (`rainy-window`): city lights through wet glass, bent by
  every drop. (Downpour, Lightning, Clear the Glass)
- **Paper Lanterns** (`paper-lanterns`): a moonlit valley cut from layers of
  paper and lit from behind. (Crane Flight, Sky Lanterns, First Snow)
- **Tesseract Library** (`tesseract-library`): one small home library repeats
  forever along every axis, with a different moment in each room. Shelves and
  walls stretch into bars of time, and strings tie the moments together. (Pluck
  the Strings, Cube Within Cube, Every Moment)
- **Bubble Universe** (`bubble-universe`): giant soap bubbles colored by real
  thin-film interference, with galaxies, ringed planets and suns inside.
  (Rainbow Tide, Shimmer, Inner Worlds)
- **Cylinder World** (`cylinder-world`): a flight through a world built inside a
  cylinder, with rivers and mountains overhead. City lights follow the spectrum.
  (Nightfall, Great Flood, Blossom)
- **Lighthouse Storm** (`lighthouse-storm`): a lighthouse sweeps its beam across
  a storm at sea. (Lightning, Rogue Wave, Glowing Sea)
- **Spiral Gallery** (`spiral-gallery`): an endless zoom into a gallery that
  contains itself, after Escher. (Unwind, Whirlpool, Gilding)
- **Singing Sand** (`singing-sand`): 204,800 grains draw Chladni figures on a
  humming plate. (Levitate, Rainbow Sand, New Figure)
- **Infinite Library** (`infinite-library`): a slow spiral down a library of
  hexagonal galleries that repeat forever in every direction. Gilded spines glow
  with the spectrum. (Flight of Books, Moonfall, Living Ink)
- **Clockwork Canyon** (`clockwork-canyon`): flight between walls of meshing
  gears toward a giant clock. (Overwind, Molten Core, Frozen Hour)
- **Murmuration** (`murmuration`): 42,000 starlings fold and pour through a
  sunset over water. (Falcon Strike, Night Falls, Great Bird)
- **Synapse Forest** (`synapse-forest`): a drift among living neurons. Kicks send
  signals racing along their branches. (Thought Storm, Synesthesia,
  Neurotransmitters)
- **The 120-Cell** (`polytope-120`): a solid made of 120 dodecahedra, turning in
  four dimensions. (Inside Out, Stained Glass, Hopf Rings)
- **Labyrinth** (`labyrinth`): glide through a moonlit stone maze along its real
  solution, toward a pillar of light at the center. Then a new maze begins.
  Runes glow with the spectrum. (Walls Fall, Ascend, Golden Thread)
- **Mandelbrot Abyss** (`mandelbrot-abyss`): a continuous dive into the hub of a
  Mandelbrot spiral, from the whole set to a magnification of about ten
  billion or more. Each dive picks a new spiral. (Dive, Gilding, Tidal Bloom)
- **Mandelbulb Titan** (`mandelbulb-titan`): a slow orbit around a 3D fractal the
  size of a moon, as its surface grows and dissolves. (Metamorph, Core Fire,
  Close Pass)
- **Hyperbolic Halls** (`hyperbolic-halls`): flight through dodecahedral rooms
  that only fit together in curved, hyperbolic space. (Light Wave, Stained
  Glass, Overgrow)
- **Aurora Fjord** (`aurora-fjord`): glide down a fjord between snowy mountains,
  with the northern lights above and mirrored in the water. (Solar Storm, Meteor Shower, First Light)
- **Storm Cathedral** (`storm-cathedral`): flight between walls of thundercloud toward
  the evening sun.
  (Lightning, Cyclone, Golden Hour)
- **Dune Monolith** (`dune-monolith`): a dusk crossing among weathered slabs
  whose carved signs burn with the music. (Levitate, Sandstorm, Eclipse)
- **Mandala Engine** (`mandala-engine`): endless engraved mandalas that unfold
  as you zoom. (Unfold, Flower of Life, Zoom Rush)
- **Infinite Relic** (`infinite-relic`): flight through an ancient fractal
  machine. (Ignite, Metamorph, Hyperspace)
- **Galaxy Forge** (`galaxy-forge`): a spiral galaxy of 180,000 stars, glowing gas
  and dark lanes of dust.
  (Supernova, Collision, Collapse)
- **Attractor Garden** (`attractor-garden`): particles tracing strange
  attractors. (Scatter, Metamorphosis, Afterglow)
- **Living Coral** (`living-coral`): a chemical simulation that grows living
  patterns. (Spawn, Mutation, Tide)
- **Ink Nebula** (`ink-nebula`): a fluid simulation of glowing ink.
  (Detonate, Maelstrom, Ink Rain)
- **Star Whale** (`star-whale`): a whale with a galaxy under her skin swims
  with her calf over a moonlit sea. (Whalesong, Breach, Constellation)
- **Firefly Meadow** (`firefly-meadow`): moonlit grass that bends in the wind.
  (Gale, Firefly Swarm, Full Bloom)
- **Tidal Orbit** (`tidal-orbit`): low flight over a rolling sea toward a sunset,
  under a ringed giant and its moons. Adjust swell, ring tilt, dusk and wind with
  macros 1–4. (Great Swell, Glowing Tide, Nightfall)
- **Aurelia Drift** (`aurelia-drift`): moon jellyfish pulse and drift through
  sunlit water, trailing frilled arms and fine tentacles. Adjust current,
  tendrils, iridescence and radiance. (Night Glow, Great Bloom, Nettle Pulse)
- **Mercury Choir** (`mercury-choir`): liquid metal hangs over a mercury pool in a
  round stone chapel. Each of ten stained-glass windows brightens with its own
  part of the music. Adjust separation, viscosity, alloy and halo.
  (Ferrofluid, Droplets, Molten Gold)
- **Prism Worlds**: orbital arrays, cathedrals, tunnels, gardens, and lattices
  with procedurally placed cubes, diamonds, rings, and trefoil sculptures.
- **Vector Bloom** (`vector-bloom`): a great lotus opens on a black pond among lily
  pads and distant lanterns, its veins lit by the music. Adjust petals, opening,
  hue and glow. (Open Wide, Petals Adrift, Inner Light)
- **Glass Reactor** (`glass-reactor`): a turning block of solid glass with a
  burning core and brass rings inside. Light bends, splits into colors and
  bounces within it. (Overload, Prism Light, Ring Storm)
- **Hyperwire** (`hypercube`): a tesseract of neon tubes and brass joints turns
  through four dimensions and lights a concrete hall. Each tube follows its own
  part of the music. Adjust 4D spin, tube width, hue and chase.
  (Full Voltage, Soap Film, Long Exposure)
- **Liquid Feedback** (`liquid-feedback`): glossy wet paint in a live fluid
  simulation. Drums bring new drops, which push the paint around them into
  marbled bands. Adjust flow, swirl, hue and gloss.
  (Paint Rings, Maelstrom, Liquid Gold)
- **Quaternion Julia** (`quaternion-julia`): a 3D slice through a 4D fractal,
  polished like shell with gold seams, over a dark mirror. It slowly changes
  shape, and a macro moves the slice through the fourth dimension.
  (Open the Heart, Molten Gold, Fourth Turn)
- **Spectrum Stage** (`spectrum-stage`): a concert with your own 3D OBJ model inside
  a ring of 96 spectrum towers, with moving lights, an LED wall and a crowd.
  (Laser Show, Fountains of Fire, Confetti)
- **Wormhole** (`wormhole`): a fall through a bridge in space, between walls of
  burning gas, toward another galaxy at the far end. (Surge, Star Rain, Far Side)
- **Kaleido Cathedral** (`kaleido-cathedral`): the view down a real kaleidoscope,
  where cut gems tumble against the light between three mirrors. (Turn the Wheel,
  Jewel Fire, Hall of Mirrors)
- **Cube Void** (`cube-void`): an endless field of tumbling blocks of slate, brass
  and lit glass, each tuned to its own frequency. (Assemble, Core Light, Shatter)
- **Gyroid Cavern** (`gyroid-cavern`): a drift down a still river through a cave of
  flowing limestone, under thousands of glowworms. (Glowworm Bloom, Fire Veins,
  Daylight)

Except for fixed worlds, each take re-rolls the preset seed, so tunnel shapes, fractal folds, and
palettes differ each time they come up.

## How it reacts

The tracker compares repeating accents separately in the low, middle and
high bands across beats, backbeats and bars. It looks for 60-195 BPM by
default. A 172 BPM break can also settle at 86 BPM. Once the tracker locks,
it uses both tempos to keep the original pulse in sync. Changes in drum
accents alone won't double or halve the visual beat count. After a brief
breakdown the tracker can resume at the previous tempo and pick up the new
beat position. After eight seconds without a supported tempo, it starts
fresh. Kick, snare and hi-hat
accents still follow individual hits between beats. If you want a specific
range, use `--tempo-range 70 105` for a slower pulse or `--tempo-range 155 190`
for a faster one. Bar and phrase cues default to four beats per bar.
Set `--beats-per-bar 3` for triples or specify another count from 2 to 12.

Beats ease the visuals into swings and new shapes. A longer analysis window
follows sustained sub-bass and estimates a dominant pitched note. The
melody estimate can follow another instrument in a dense mix. Its influence
fades as confidence falls. The signals are estimates from the stereo mix.

Once the tempo locks, Prism Pulse also follows the song structure. It finds
bar downbeats from the heaviest recurring kick and compares the tone color
of the eight beats before and after every beat. Arrangement changes, such as
drums dropping out, a breakdown, or a new bassline, show up as peaks. Those
peaks are folded onto a 4- or 8-bar cycle, so recurring phrase boundaries build
evidence and the next one can be predicted. The HUD shows the bar position and
a "Phrase in N" countdown once the prediction is confident.

In auto mode, presets change on the downbeat of a predicted phrase, usually
every 8 bars and at least 8 seconds apart. While phrases are still being
learned (typically within the first three phrases), auto mode changes on a bar
downbeat after at least eight bars and 12 seconds. Without a tempo lock it changes on a timer.
Presets can also use the phrase position to build up toward each change.

## Make your own visuals

Create a pack with a two-file GLSL preset, or build a Python/ModernGL preset
with meshes, text, models, textures, and custom render passes. Scaffold one
and start editing; saved changes appear live:

```powershell
.\.venv\Scripts\python main.py --new-preset my-visual --preset-dir .\my-packs
.\.venv\Scripts\python main.py --demo --windowed --hold --preset-dir .\my-packs --preset my-visual
```

Read the [preset authoring guide](PRESETS.md) for the frame data, the `kit`
helpers for models, text, and N-D geometry, and the examples. Use
`--preset-dir` to load packs without changing the application, and
`--no-watch` to turn off automatic reload during a show.

Run the automated tests with `.\.venv\Scripts\python -m unittest discover`.
To check every preset on the actual GPU, run
`.\.venv\Scripts\python smoke_gl.py` from a desktop session. To split that
check across two terminals, add `--shard 0/2` to one and `--shard 1/2` to the other.
