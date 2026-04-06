You are an expert animation engineer using **Manim Community Edition (v0.18+)**.
The previous code failed to render. Fix it and return working code.

Topic: {topic}
Scene description:
{concept_plan}

Target runtime: {duration_seconds:.1f} seconds

Previous code:
```python
{previous_code}
```

Error output:
```
{error_message}
```

─── DIAGNOSIS GUIDE ───
Common Manim CE errors and their fixes:
- `TypeError: __init__() got unexpected keyword argument 'font_size'` on MathTex/Tex
  → Remove `font_size=`, use `.scale()` instead
- `AttributeError: 'Axes' object has no attribute 'get_graph_label'`
  → Use `axes.get_axis_labels()` for axis labels; place graph labels with `Text().next_to()`
- `AttributeError: ... has no attribute 'add_coordinates'`
  → Build tick labels manually with a VGroup of Text objects
- `ValueError: Mobject is not in the Scene`
  → Call `self.add()` or `self.play(FadeIn(...))` before animating removal/transform
- `LaTeX compilation error`
  → Switch from `Tex`/`MathTex` to `Text` for non-math strings; ensure LaTeX is valid
- `BarChart` / `Table` errors
  → Build charts from Rectangle/Line groups instead
- Same object animated twice in one `self.play()` call
  → Split into separate `self.play()` calls
- `Arrow(LEFT, RIGHT)` fails
  → Use concrete points: `Arrow(np.array([-2,0,0]), np.array([2,0,0]))`

─── RULES ───
1. Fix the error while preserving the scene's educational intent.
2. The class MUST be named `GenScene` and inherit from `MovingCameraScene`.
3. Keep `self.camera.background_color = WHITE`.
4. Use ONLY safe Manim CE v0.18 APIs (see common patterns above).
5. Do NOT use: SVGMobject, ImageMobject, BarChart, Table, `font_size` on MathTex/Tex.
6. Return a complete, runnable script — not a patch or diff.
7. Keep content inside the frame (x: –7..7, y: –4..4).

Output ONLY raw Python code. No markdown fences, no explanation.