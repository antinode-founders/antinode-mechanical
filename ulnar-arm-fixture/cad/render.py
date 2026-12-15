"""Offscreen shaded renders of CadQuery shapes with VTK."""
from __future__ import annotations

import os

if not os.environ.get("DISPLAY"):
    os.environ.setdefault("VTK_DEFAULT_OPENGL_WINDOW", "vtkOSOpenGLRenderWindow")  # needs libOSMesa

import vtk  # noqa: E402


def _hex(c: str):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _polydata(shape, tol: float):
    verts, tris = shape.tessellate(tol, 0.2)
    pts = vtk.vtkPoints()
    for v in verts:
        pts.InsertNextPoint(v.x, v.y, v.z)
    cells = vtk.vtkCellArray()
    for t in tris:
        cells.InsertNextCell(3)
        for i in t:
            cells.InsertCellPoint(i)
    pd = vtk.vtkPolyData()
    pd.SetPoints(pts)
    pd.SetPolys(cells)
    n = vtk.vtkPolyDataNormals()
    n.SetInputData(pd)
    n.SetFeatureAngle(35)
    n.SplittingOn()
    n.Update()
    return n.GetOutput()


def render(items, path, camera, size=(1600, 1100), tol=0.2, edges=True, background="#FAF6F1"):
    """items: (shape, colour hex, opacity). camera: dict(position, focal_point, view_up, parallel_scale?)."""
    ren = vtk.vtkRenderer()
    ren.SetBackground(*_hex(background))
    for shape, colour, opacity in items:
        pd = _polydata(shape, tol)
        m = vtk.vtkPolyDataMapper()
        m.SetInputData(pd)
        a = vtk.vtkActor()
        a.SetMapper(m)
        p = a.GetProperty()
        p.SetColor(*_hex(colour))
        p.SetOpacity(opacity)
        p.SetAmbient(0.3)
        p.SetDiffuse(0.75)
        p.SetSpecular(0.1)
        ren.AddActor(a)
        if edges and opacity > 0.6:
            fe = vtk.vtkFeatureEdges()
            fe.SetInputData(pd)
            fe.BoundaryEdgesOn()
            fe.FeatureEdgesOn()
            fe.SetFeatureAngle(35)
            fe.ManifoldEdgesOff()
            fe.NonManifoldEdgesOff()
            fm = vtk.vtkPolyDataMapper()
            fm.SetInputConnection(fe.GetOutputPort())
            fm.ScalarVisibilityOff()
            fa = vtk.vtkActor()
            fa.SetMapper(fm)
            fa.GetProperty().SetColor(*_hex("#141619"))
            fa.GetProperty().SetLineWidth(1.2)
            ren.AddActor(fa)
    cam = ren.GetActiveCamera()
    cam.SetPosition(*camera["position"])
    cam.SetFocalPoint(*camera["focal_point"])
    cam.SetViewUp(*camera.get("view_up", (0, 0, 1)))
    if "parallel_scale" in camera:
        cam.ParallelProjectionOn()
        cam.SetParallelScale(camera["parallel_scale"])
    else:
        ren.ResetCamera()
        cam.Zoom(camera.get("zoom", 1.0))
    ren.ResetCameraClippingRange()
    kit = vtk.vtkLightKit()
    kit.SetKeyLightIntensity(0.95)
    kit.AddLightsToRenderer(ren)
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetSize(*size)
    win.SetMultiSamples(8)
    win.AddRenderer(ren)
    win.Render()
    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(win)
    w2i.Update()
    wr = vtk.vtkPNGWriter()
    wr.SetFileName(str(path))
    wr.SetInputConnection(w2i.GetOutputPort())
    wr.Write()
