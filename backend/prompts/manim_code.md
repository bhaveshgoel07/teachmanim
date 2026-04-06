You are an expert animation engineer using **Manim Community Edition (v0.18+)**.
Generate a complete, runnable Python script that teaches the topic below.

Topic: {topic}
Scene description:
{concept_plan}

Narration text:
{narration_text}

Target runtime: {duration_seconds:.1f} seconds

{feedback_block}

─── TIMING ───
The animation MUST run for approximately {duration_seconds:.1f} seconds.
- Sum every `run_time=` and `self.wait()` to hit the target.
- Use `self.wait(0.3)` to `self.wait(2.0)` between beats for pacing.
- Never use `self.wait()` without an argument (defaults to 1 s — easy to lose track).

─── MANDATORY CODE STRUCTURE ───
```
from manim import *

class GenScene(MovingCameraScene):
    def construct(self):
        self.camera.background_color = WHITE
        ...
```
- The class MUST be named `GenScene` and inherit from `MovingCameraScene`.
- The file MUST start with `from manim import *`.
- All logic goes inside `construct(self)`.

─── SAFE API PATTERNS (use these, nothing else) ───
Mobjects   : Text, MathTex, Tex, VGroup, Circle, Square, Rectangle,
             RoundedRectangle, Line, Arrow, DashedLine, Dot,
             NumberLine, Axes, NumberPlane, Polygon, Triangle, Star,
             Brace, BraceBetweenPoints, SurroundingRectangle,
             DecimalNumber, Integer, Annulus, Arc, Sector, Ellipse
Animations : Write, Create, FadeIn, FadeOut, GrowFromCenter,
             Transform, ReplacementTransform, Indicate, Flash,
             DrawBorderThenFill, GrowArrow, LaggedStart,
             AnimationGroup, Succession, MoveAlongPath, Rotate,
             ScaleInPlace, ShrinkToCenter, Circumscribe, Wiggle,
             FadeTransform, TransformMatchingShapes
Positioning: .next_to(), .move_to(), .shift(), .align_to(),
             .to_edge(), .to_corner(), .arrange(), .scale()
Colors     : WHITE, BLACK, RED, GREEN, BLUE, YELLOW, ORANGE, PINK,
             PURPLE, TEAL, GOLD, MAROON, GRAY, GRAY_A–E,
             RED_A–E, BLUE_A–E, GREEN_A–E, TEAL_A–E
Constants  : UP, DOWN, LEFT, RIGHT, ORIGIN, UL, UR, DL, DR,
             PI, TAU, DEGREES
Methods    : self.play(), self.wait(), self.add(), self.remove(),
             self.camera.frame.animate.set_width(),
             self.camera.frame.animate.move_to()

─── THINGS THAT BREAK — AVOID THESE ───
- `SVGMobject`, `ImageMobject`, external files, network calls
- `always_redraw` with lambda closures over mutable locals (use `ValueTracker` instead)
- `BarChart`, `Table` (constructor differences across versions; build charts from Rectangle groups)
- `get_graph_label` — use `Axes.get_axis_labels()` and manual `Text` for graph labels
- `add_coordinates` — build tick labels manually if needed
- Passing `font_size` to `MathTex` or `Tex` — use `.scale()` instead
- Color strings like `"#FF0000"` — use named constants (`RED`)
- `self.play(FadeIn(group), Write(group))` — don't animate the same mobject twice in one `self.play()` call
- `Arrow(LEFT, RIGHT)` with raw directions — always use concrete point positions
- `rate_func` values that don't exist — stick with `smooth`, `linear`, `rush_into`, `rush_from`, `there_and_back`

─── VISUAL QUALITY ───
- White background, dark text/strokes (`BLACK`, `GRAY_D`, `BLUE_D`, etc.)
- Keep all content inside the visible frame (roughly –7 to 7 horizontal, –4 to 4 vertical)
- Use font_size 30–44 for body text, 48–56 for titles
- Group related items with VGroup and use `.arrange()` for clean layouts
- Label axes, shapes, and equations so the viewer understands what they see
- Create at least 5–8 distinct visual beats (self.play calls) for a 60-second video

─── EDUCATIONAL INTENT ───
- Every visual must teach something from the concept plan and narration.
- Build up complexity: introduce one idea at a time, transform it, then connect it.
- Do NOT generate filler cards saying "Idea", "Process", "Result" — show the actual math, diagram, or concept.
- If the topic involves math, show the actual equations and transformations.
- If the topic involves a process, show the actual steps with labeled diagrams.

Output ONLY raw Python code. No markdown fences, no explanation, no commentary.