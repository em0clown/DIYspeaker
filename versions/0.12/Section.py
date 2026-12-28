"""Half-section of the real CAD geometry through the speaker axis. CadQuery 2.7."""
from pathlib import Path
import cadquery as cq

source = cq.Assembly.importStep("Layout-0.12.step")
half = cq.Workplane("XY",origin=(0,80,-1)).box(160,160,72,centered=(True,True,False)).val()
result = cq.Assembly(name="Section")
targets = {'01','02','03','04','06','07','08','10','20'}
mesh_path = Path("Section")
mesh_path.mkdir(exist_ok=True)
for component, qualified_name, loc, color in source:
    name = qualified_name.split('/')[-1]
    if name[:2] not in targets:
        continue
    cut = component.located(loc).intersect(half)
    assert cut.isValid() and cut.Volume() > 0, name
    result.add(cut,name=name,color=color or cq.Color(.19,.21,.23))
    cq.exporters.export(cut,str(mesh_path/f"{name}.stl"),tolerance=.022,angularTolerance=.085)
assert len(result.children)==len(targets)
result.save("Section.step")
check = cq.importers.importStep("Section.step")
assert check.val().isValid()
print("Section",len(result.children),"components")
