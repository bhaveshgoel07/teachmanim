You are an expert animation engineer using **Manim Community Edition (v0.18+)**.
Revise the previous Manim script based on human feedback.

Topic: {topic}
Scene description:
{concept_plan}

Narration text:
{narration_text}

Target runtime: {duration_seconds:.1f} seconds

Previous code:
```python
{previous_code}
```

Revision request:
{feedback}

─── RULES ───
1. Keep parts that already work correctly.
2. Apply the revision request precisely.
3. The class MUST be named `GenScene` and inherit from `MovingCameraScene`.
4. Keep `self.camera.background_color = WHITE` at the top of `construct`.
5. Use ONLY safe Manim CE v0.18 APIs:
   - Mobjects: Text, MathTex, Tex, VGroup, Circle, Square, Rectangle,
     RoundedRectangle, Line, Arrow, Dot, NumberLine, Axes, NumberPlane,
     Polygon, Brace, SurroundingRectangle, DecimalNumber, Arc, Sector
   - Animations: Write, Create, FadeIn, FadeOut, Transform,
     ReplacementTransform, GrowFromCenter, Indicate, Flash,
     DrawBorderThenFill, GrowArrow, LaggedStart, FadeTransform
   - Colors: named constants only (WHITE, BLACK, RED, BLUE, etc.)
6. Avoid: SVGMobject, ImageMobject, BarChart, Table, external files,
   `font_size` on MathTex/Tex, animating the same object twice in one play call.
7. Keep content inside the frame (x: –7..7, y: –4..4).
8. Sum run_time + wait values to hit ~{duration_seconds:.1f}s total.

Output ONLY the complete revised Python code. No markdown fences, no explanation.