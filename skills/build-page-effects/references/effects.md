# Effects by name

Find the effect by what the person said. "Goes wrong" is what to check before calling it done.
Sources: [sources.md](sources.md).

## Tied to scrolling

| What people say | Name | Build it with | Goes wrong |
|---|---|---|---|
| "The cards pile up as you go down" | Stacking cards | `position: sticky` on each card, `top` a little larger each time | A card taller than a phone screen can never be read to its end; the focused link is under another card |
| "The menu stays at the top" | Sticky header | `position: sticky; top: 0`, plus `scroll-padding-top` on `html` | Covers the title that an anchor link jumps to; eats a third of a phone held sideways |
| "The picture stays while the text moves" | Sticky column (pinned section) | A two-column grid, `position: sticky; align-self: start` on one column | A parent with `overflow: hidden` turns it off; on a phone it should go back to one column |
| "The background moves slower" | Parallax | `animation-timeline: scroll()` moving `transform` | Makes some people dizzy: off with reduced motion. Text over it loses contrast as it moves |
| "Things appear as you go down" | Scroll reveal | `animation-timeline: view()`, or `IntersectionObserver` adding a class | Content starts at `opacity: 0` and stays there if the script fails; the first screen fades in and delays LCP |
| "The page tells a story while you scroll" | Scrollytelling | A sticky figure beside steps of text; the step in view changes the figure | The story exists only in the graphic; the text alone has to be enough |
| "You scroll down and it goes sideways" | Horizontal scroll section | A row with `overflow-x: auto` and `scroll-snap-type` | Taking over the wheel traps people. Let them scroll the row themselves and show that there is more |
| "It clicks into place" | Scroll snap | `scroll-snap-type` on the container, `scroll-snap-align` on the items | `mandatory` with an item taller than the screen makes its end unreachable: use `proximity` |
| "The photo grows as you scroll" | Zoom on scroll | `animation-timeline: view()` on `transform: scale()` | Animating `width` makes the page jump; a small image scaled up goes blurry |
| "The words light up as you read" | Text highlight on scroll | `animation-timeline: view()` on the color of each line or word | The dim state fails contrast for anyone who stops there |
| "The line that shows how much is left" | Reading progress bar | A fixed bar, `animation-timeline: scroll()` on `transform: scaleX()` | Only useful on long reading; it is decoration, so `aria-hidden` |

## Moves by itself

| What people say | Name | Build it with | Goes wrong |
|---|---|---|---|
| "The logos go past like a news ticker" | Marquee (ticker) | Two copies in a flex track, `translateX` of exactly one copy plus its gap | No pause button; a hole on wide screens; the copies read aloud twice |
| "The photos change on their own" | Carousel (slider) | A row with scroll snap, previous and next buttons, a pause button | Rotates while someone reads or has focus inside; slides nobody sees. Often a plain grid is better |
| "The number goes up to 500" | Number counter | The final number in the HTML, counted up by script when it comes into view | Shows 0 without JavaScript or to a search engine; the width jumps: `font-variant-numeric: tabular-nums` |
| "As if someone were typing" | Typewriter | The whole text in the HTML, revealed letter by letter | Text missing until it ends; the page below jumps as lines are added |
| "The letters come in one by one" | Split text | One hidden copy of the text for screen readers, an `aria-hidden` copy split into words, then letters | Letters read one at a time; a word cut between two lines: wrap each word in `white-space: nowrap` |
| "A video behind the title" | Background video | `<video muted loop playsinline poster>` | No pause button; heavy on mobile data; text hard to read over it |
| "The background is alive" | Animated gradient, grain, particles | CSS for gradients, `<canvas>` for particles | Runs while off screen and drains the battery; no pause |

## Follows the pointer

| What people say | Name | Build it with | Goes wrong |
|---|---|---|---|
| "It lifts when you go over it" | Hover lift | `:hover` and `:focus-visible`, `transform` and a shadow | Information that exists only on hover; on touch it sticks: `@media (hover: hover)` |
| "The card tilts with the mouse" | Tilt | `pointermove` setting CSS variables read by `rotateX`/`rotateY` | Text tilts too and gets hard to read; more than a few degrees feels like a toy |
| "The button pulls the mouse" | Magnetic button | The same variables, moving the label a few pixels | The clickable area moves away from the pointer |
| "A light follows the mouse" | Spotlight | A radial gradient placed with CSS variables | Used to reveal content that touch users never see |
| "Something trails behind the mouse" | Cursor trail | `<canvas>` with `pointer-events: none` | Blocks clicks if it takes pointer events; tiring on a page meant for reading |
| "The arrow is a circle" | Custom cursor | `cursor: url()` first; an element that follows only if needed | Lags behind the hand; loses the text and link cursors that tell people what they can do |
| "You move it with the mouse" | Drag and drop | Pointer events, plus "Move up" and "Move down" buttons | No way to do it without dragging |
| "You slide to compare the two photos" | Before and after slider | `<input type="range">` over two images, `clip-path` on one | A custom handle that the keyboard cannot move |

## Opens and closes

| What people say | Name | Build it with | Goes wrong |
|---|---|---|---|
| "The questions that open" | Accordion | `<details>` and `<summary>`; the same `name` on each to keep one open | Hides what most people came to read |
| "The little tabs" | Tabs | Buttons with `role="tab"`, arrow keys, one panel shown | Built as links that lose their place; content that people need to compare side by side |
| "The window on top" | Modal dialog | `<dialog>` and `showModal()`; see `name-every-dialog` | Opens by itself on arrival |
| "The panel that comes in from the side" | Drawer | The same `<dialog>`, placed at the edge | The page behind keeps scrolling |
| "The three lines" | Hamburger menu | A button with `aria-expanded` that opens the `<nav>` | Used on a wide screen with room for the links |
| "The small text when you go over it" | Tooltip | `popover`, opened by hover and by focus | Cannot be dismissed with Escape; disappears when the pointer moves onto it; holds essential information |
| "The message that pops up and leaves" | Toast | An element with `role="status"` that exists before the text arrives | Gone before it is read; carries the only "undo" |

## Between two states or pages

| What people say | Name | Build it with | Goes wrong |
|---|---|---|---|
| "It fades from one page to the next" | Page transition | `@view-transition { navigation: auto; }` | Delays every click; keep it short |
| "The photo grows into the next page" | Shared element | The same `view-transition-name` on both sides | Two elements with one name at a time cancel the whole transition |
| "They rearrange themselves smoothly" | Layout animation (FLIP) | `document.startViewTransition()`, or measure and animate `transform` | Animating `top`, `left`, `width` or `height` |
| "The logo before the page loads" | Preloader | Usually nothing: show the page | Makes a fast page slow |
| "The grey shapes while it loads" | Skeleton | Blocks of the size the content will have | A different size, so everything jumps when it arrives |

## Words for layout and surface

| What people say | Name | Build it with | Goes wrong |
|---|---|---|---|
| "The big part at the top" | Hero | A heading that says what this is, one main action | Fills the screen and hides that there is more below |
| "What you see before scrolling" | Above the fold | Nothing: its height differs on every screen | Squeezing everything into it |
| "Boxes of different sizes that fit together" | Bento grid | CSS grid with `grid-column: span 2` on some | The visual order and the Tab order stop matching |
| "Like the photos on a wall" | Masonry | CSS columns, or a grid with rows | With columns the reading order goes down, not across |
| "Frosted glass" | Glass effect | `backdrop-filter: blur()` over a half-opaque color | Text contrast depends on what passes behind it |
| "Old computer dots" | Dither | An image prepared that way, or a small canvas | Flickers when resized; unreadable under text |
| "An object you can turn" | 3D scene | A `<canvas>` with a still image as its first state | Megabytes for one ornament; nothing for whoever cannot load it |
