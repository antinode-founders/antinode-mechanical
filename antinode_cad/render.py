"""Shaded renders with VTK, offscreen, styled by style/render.yaml and
style/materials.yaml. Needs an OpenGL context: a desktop, or EGL/OSMesa
on a headless machine (e.g. apt install libegl1)."""
from __future__ import annotations

import math
from pathlib import Path

import cadquery as cq
from cadquery.occ_impl.assembly import toVTKAssy
from vtkmodules.vtkIOImage import vtkPNGWriter
from vtkmodules.vtkRenderingCore import vtkLightKit, vtkRenderer, vtkRenderWindow, vtkWindowToImageFilter
import vtkmodules.vtkRenderingOpenGL2  # noqa: F401  (registers the OpenGL backend)

from . import Assembly, Placed, Render, _colour, material, style


def _rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _cut(shape: cq.Shape, x: float) -> cq.Shape:
    bb = shape.BoundingBox()
    if bb.xmax <= x:
        return shape
    return shape.cut(cq.Solid.makeBox(bb.xlen + 10, bb.ylen + 10, bb.zlen + 10,
                                      cq.Vector(x, bb.ymin - 5, bb.zmin - 5)))


def render(r: Render, path: Path) -> None:
    s = style("render")
    items = r.items.items if isinstance(r.items, Assembly) else r.items
    assy = cq.Assembly()
    for i, p in enumerate(items):
        solid = p.solid if r.section_x is None else _cut(p.solid, r.section_x)
        assy.add(solid, name=f"{p.part.name}_{i}", color=_colour(material(p.part.material)))

    ren = vtkRenderer()
    for act in toVTKAssy(assy, edges=s["edges"], edgecolor=(*_rgb(s["edge_colour"]), 1.0),
                         linewidth=s["edge_width"], tolerance=s["tolerance"],
                         angularTolerance=s["angular_tolerance"]):
        ren.AddActor(act)
    # specular per material, by matching actor colour
    spec = {tuple(round(c, 3) for c in _rgb(m["colour"])): m for m in style("materials").values()}
    acts = ren.GetActors(); acts.InitTraversal()
    for _ in range(acts.GetNumberOfItems()):
        a = acts.GetNextActor(); pr = a.GetProperty()
        m = spec.get(tuple(round(c, 3) for c in pr.GetColor()))
        pr.SetAmbient(s.get("ambient", 0.0)); pr.SetDiffuse(1.0)
        if m:
            pr.SetSpecular(m.get("specular", 0.2)); pr.SetSpecularPower(m.get("specular_power", 10))

    ren.SetBackground(*_rgb(s["background"])); ren.SetBackground2(*_rgb(s["background_top"]))
    ren.GradientBackgroundOn()
    kit = vtkLightKit(); kit.SetKeyLightIntensity(s.get("light", 1.0)); kit.AddLightsToRenderer(ren)

    cam_s = s["cameras"][r.camera]
    cam = ren.GetActiveCamera()
    cam.SetFocalPoint(0, 0, 0); cam.SetViewUp(0, 0, 1)
    el, az = math.radians(cam_s["elevation"]), math.radians(cam_s["azimuth"])
    cam.SetPosition(math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
    cam.SetParallelProjection(bool(cam_s.get("orthographic", False)))
    ren.ResetCamera(); cam.Zoom(s.get("zoom", 1.0) * r.zoom)
    ren.ResetCameraClippingRange()

    win = vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren)
    win.SetSize(*s["size"]); win.SetMultiSamples(0); ren.SetUseFXAA(True)
    win.Render()
    grab = vtkWindowToImageFilter(); grab.SetInput(win); grab.Update()
    w = vtkPNGWriter(); w.SetFileName(str(path)); w.SetInputConnection(grab.GetOutputPort()); w.Write()
    win.Finalize()
