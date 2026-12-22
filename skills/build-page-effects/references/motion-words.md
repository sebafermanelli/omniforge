# Motion words

What to change when someone says how it should feel. The numbers are starting points chosen by
this repository, not a standard: use the project's own tokens when it has them.

## What people say

| They say | Try |
|---|---|
| "Snappier" | Shorter (120 to 180 ms), `ease-out`, less distance |
| "Smoother" | Usually a curve problem, not a speed one: `ease-out` instead of `linear`, and only `transform` and `opacity` |
| "More elegant" | Fewer things moving, less distance (8 to 16px), 300 to 500 ms, no overshoot |
| "Playful" | A small overshoot, a stagger between items |
| "Heavy", "premium" | Slower start and stop: `ease-in-out`, 400 to 600 ms |
| "It feels slow" | Shorten the delay before it starts, then the duration |
| "It feels robotic" | `linear` where a curve belongs, or every item starting at the same instant |
| "Too much" | Keep the one that explains something, remove the rest |

## The vocabulary

| Word | What it is | In CSS |
|---|---|---|
| Duration | How long it takes. Small things and exits are shorter | `120ms` to `500ms` in an interface |
| Delay | The wait before it starts | `animation-delay` |
| Easing | How speed changes along the way | `animation-timing-function` |
| Ease-out | Fast, then settles. For what enters or answers a click | `cubic-bezier(0.2, 0, 0, 1)` |
| Ease-in | Slow, then leaves. For what goes away | `cubic-bezier(0.4, 0, 1, 1)` |
| Ease-in-out | Slow at both ends. For what moves from one place to another | `ease-in-out` |
| Linear | Constant speed. For spinners, tickers and anything tied to scroll | `linear` |
| Spring | Moves as if pulled by a spring; stiffness and damping instead of a duration | `linear()` with many points, or a library |
| Overshoot | Goes a little past the end and comes back | `cubic-bezier(0.34, 1.4, 0.64, 1)` |
| Bounce | Hits the end and rebounds several times. Rarely right in an interface | `linear()` with many points |
| Anticipation | A small move backwards before the main one | A first keyframe the other way |
| Follow-through | Parts that arrive a moment after the main body | The same animation, a small delay on the parts |
| Stagger | Items start one after another | `animation-delay: calc(var(--i) * 40ms)`; cap the total near 400 ms |
| Choreography | The order in which everything on screen moves | One thing leads, the rest follow |
| Crossfade | One fades out while the other fades in, in the same place | Two `opacity` animations at once |
| Fade-through | The old one leaves completely, then the new one enters | `opacity` out, then in |
| Morph | One shape becomes another | `clip-path` or an SVG path with the same number of points |
| Mask reveal | Uncovered by an edge that moves | `clip-path: inset()` |
| Squash and stretch | Deforms with speed and impact, keeping its volume | `scale: 1.1 0.9` |
| Arc | Moves along a curve instead of a straight line | `offset-path`, or a different easing on x and y |
| Secondary motion | A small movement that supports the main one | Later and smaller than the main one |
| Pulse | Grows and shrinks to call attention | A few times, then stop |
| Shake | Short sideways movement that says no | Together with a message in text |
| Loop, ping-pong | Repeats from the start, or back and forth | `infinite`, `alternate`; needs a pause button after five seconds |
| Interruptible | Can change direction halfway without jumping | `transition` rather than `@keyframes` |
| Enter and exit | How something appears and goes | `@starting-style` and `transition-behavior: allow-discrete` |

Never flash anything more than three times in one second.
