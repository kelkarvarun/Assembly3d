import io, os, re, json, math, shutil, tempfile, zipfile
from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="Assembly3D AI · KONSTRUNDA", page_icon="🪑", layout="wide")
st.markdown("""
<style>
.block-container{padding-top:1.2rem;max-width:1550px}
.hero{padding:1.1rem 1.4rem;border:1px solid #d6deea;border-radius:16px;background:linear-gradient(120deg,#f6f9ff,#fbfaf6)}
.muted{color:#667085;font-size:.9rem}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>🪑 Assembly3D AI · KONSTRUNDA</h1><p><b>PDF assembly manual → interactive 3D assembly</b></p><p class="muted">Custom project based on IKEA assembly instruction AA-2617529-2 · 20 pages · 19 illustrated steps</p></div>', unsafe_allow_html=True)
st.warning("DIMENSION NOTE: The supplied manual does not specify complete panel dimensions. The initial 400 × 400 × 450 mm model is an editable visual approximation, not a verified IKEA specification or manufacturing model.")

HARDWARE = [
    {"part":"118331","description":"Screw / connector bolt","quantity":20},
    {"part":"109546","description":"Screw","quantity":4},
    {"part":"101350","description":"Ribbed wooden dowel","quantity":16},
    {"part":"101343","description":"Ribbed wooden dowel","quantity":4},
    {"part":"102509","description":"Cam lock","quantity":20},
    {"part":"122628","description":"Plastic foot / glide","quantity":4},
]

STEPS = [
("Prepare the connector dowels", "Prepare the two narrow support pieces and insert the long ribbed dowels (101350) into the indicated holes. The manual shows 4 pieces in this operation.", "Page 4"),
("Insert short dowels", "Insert the short dowels (101343) into the indicated holes in the other wooden members. Do not use the longer dowel type here.", "Page 5"),
("Join the lower supports", "Bring the support members together and secure the indicated joints with 4 screws (109546). Keep the edges aligned.", "Page 6"),
("Fit connector bolts to the base", "Install 5 connector bolts (118331) in the base panel, following the hole positions shown.", "Page 7"),
("Position the first cross member", "Lower the first cross member onto the base connectors and align its holes with the fasteners.", "Page 8"),
("Lock the cam fittings", "Install and turn 5 cam locks (102509) to secure the first joint. Turn only until snug.", "Page 9"),
("Fit the next connector bolts", "Install the next group of 5 connector bolts (118331) in the base/side assembly as illustrated.", "Page 10"),
("Prepare the second support member", "Insert 2 long dowels (101350) into the indicated end holes of the support member.", "Page 10"),
("Attach the second cross member", "Position the cross member over the base and engage the connectors. Keep the assembly square.", "Page 11"),
("Lock the second joint", "Fit and tighten 3 cam locks (102509) at the illustrated joint locations.", "Page 11"),
("Fit the side panels", "Bring the two large side panels into position around the base and internal members. Engage the connector joints without forcing them.", "Page 12"),
("Secure the side panels", "Fit and turn 2 cam locks (102509) to secure the side-panel joint shown.", "Page 12"),
("Insert upper dowels", "Insert 4 long dowels (101350) into the upper edge holes, as shown.", "Page 13"),
("Install the upper connector bolts", "Install 10 connector bolts (118331) in the indicated panel positions. Check that the panels remain aligned.", "Page 14"),
("Position the top panel", "Lower the top panel onto the upright body, aligning its holes with the protruding connectors.", "Page 15"),
("Turn the assembly and prepare the feet", "Carefully turn the body over as illustrated. Insert 4 long dowels (101350) into the feet-side locations.", "Page 16"),
("Seat the top and square the body", "Check that the top is fully seated and that the body is square before final tightening.", "Page 17"),
("Tighten the remaining cam locks", "Fit and tighten the remaining 10 cam locks (102509) at the locations shown.", "Page 18"),
("Install the four feet", "Attach the 4 plastic feet (122628) with their pins. Tap gently with a hammer as illustrated, then turn the stool upright.", "Page 19"),
]

def build_parts(width, depth, height, thickness):
    w,d,h,t = width,depth,height,thickness
    return [
        {"name":"Bottom panel","kind":"Panel","size":(w,d,t),"center":(0,0,t/2),"first":1,"explode":(0,0,-h*.55)},
        {"name":"Top panel","kind":"Panel","size":(w,d,t),"center":(0,0,h-t/2),"first":15,"explode":(0,0,h*.55)},
        {"name":"Left side panel","kind":"Panel","size":(t,d,h-2*t),"center":(-w/2+t/2,0,h/2),"first":11,"explode":(-w*.65,0,0)},
        {"name":"Right side panel","kind":"Panel","size":(t,d,h-2*t),"center":(w/2-t/2,0,h/2),"first":11,"explode":(w*.65,0,0)},
        {"name":"Front panel","kind":"Panel","size":(w-2*t,t,h-2*t),"center":(0,-d/2+t/2,h/2),"first":5,"explode":(0,-d*.65,0)},
        {"name":"Back panel","kind":"Panel","size":(w-2*t,t,h-2*t),"center":(0,d/2-t/2,h/2),"first":9,"explode":(0,d*.65,0)},
        {"name":"Lower support rail A","kind":"Rail","size":(w-2*t,38,t),"center":(0,-d*.28,t*1.5),"first":1,"explode":(-w*.35,-d*.25,-h*.25)},
        {"name":"Lower support rail B","kind":"Rail","size":(w-2*t,38,t),"center":(0,d*.28,t*1.5),"first":3,"explode":(w*.35,d*.25,-h*.25)},
        {"name":"Upper support rail A","kind":"Rail","size":(w-2*t,32,t),"center":(0,-d*.28,h-t*1.5),"first":7,"explode":(-w*.35,-d*.25,h*.25)},
        {"name":"Upper support rail B","kind":"Rail","size":(w-2*t,32,t),"center":(0,d*.28,h-t*1.5),"first":9,"explode":(w*.35,d*.25,h*.25)},
        {"name":"Foot 1","kind":"Foot","size":(24,24,12),"center":(-w*.38,-d*.38,-6),"first":19,"explode":(-w*.45,-d*.45,-h*.35)},
        {"name":"Foot 2","kind":"Foot","size":(24,24,12),"center":(w*.38,-d*.38,-6),"first":19,"explode":(w*.45,-d*.45,-h*.35)},
        {"name":"Foot 3","kind":"Foot","size":(24,24,12),"center":(-w*.38,d*.38,-6),"first":19,"explode":(-w*.45,d*.45,-h*.35)},
        {"name":"Foot 4","kind":"Foot","size":(24,24,12),"center":(w*.38,d*.38,-6),"first":19,"explode":(w*.45,d*.45,-h*.35)},
    ]

def cuboid_mesh(center, size, name, color, opacity=1.0):
    cx,cy,cz=center; sx,sy,sz=size
    x=[cx-sx/2,cx+sx/2]; y=[cy-sy/2,cy+sy/2]; z=[cz-sz/2,cz+sz/2]
    verts=[(x[0],y[0],z[0]),(x[1],y[0],z[0]),(x[1],y[1],z[0]),(x[0],y[1],z[0]),
           (x[0],y[0],z[1]),(x[1],y[0],z[1]),(x[1],y[1],z[1]),(x[0],y[1],z[1])]
    i=[0,0,0,1,1,2,4,4,5,5,6,3]; j=[1,2,4,2,5,3,5,7,6,1,7,7]; k=[2,3,5,5,6,7,7,6,1,6,3,0]
    return go.Mesh3d(x=[v[0] for v in verts],y=[v[1] for v in verts],z=[v[2] for v in verts],
                     i=i,j=j,k=k,name=name,color=color,opacity=opacity,flatshading=True,hovertemplate=name+"<extra></extra>")

def make_figure(parts, step, exploded=False):
    fig=go.Figure()
    for p in parts:
        if p["first"] > step and not exploded:
            continue
        c=p["center"]
        if exploded:
            e=p["explode"]; c=(c[0]+e[0],c[1]+e[1],c[2]+e[2])
        col="#c89b63" if p["kind"] in ("Panel","Rail") else "#777f8a"
        if p["first"] > step and exploded:
            fig.add_trace(cuboid_mesh(c,p["size"],p["name"]+" (upcoming)","#b7c1ce",0.24))
        else:
            fig.add_trace(cuboid_mesh(c,p["size"],p["name"],col,0.98))
    fig.update_layout(height=610,margin=dict(l=0,r=0,t=25,b=0),paper_bgcolor="rgba(0,0,0,0)",
        scene=dict(xaxis_title="Width (mm)",yaxis_title="Depth (mm)",zaxis_title="Height (mm)",
        aspectmode="data",camera=dict(eye=dict(x=1.6,y=1.6,z=1.2))),
        legend=dict(orientation="h"))
    return fig

if "current_step" not in st.session_state: st.session_state.current_step=1
with st.sidebar:
    st.header("Model dimensions")
    width=st.number_input("External width (mm)",250,800,400,10)
    depth=st.number_input("External depth (mm)",250,800,400,10)
    height=st.number_input("External height (mm)",250,900,450,10)
    thickness=st.number_input("Panel thickness (mm)",8,40,18,1)
    st.caption("Editable placeholder dimensions. Replace with measured values before engineering use.")
    exploded=st.toggle("Exploded view",value=False)
    st.divider()
    st.markdown("**Source manual**")
    st.caption("AA-2617529-2 · Pages 3–19")
    st.download_button("Download step list (CSV)",pd.DataFrame([{"step":i+1,"operation":s[0],"manual_page":s[2]} for i,s in enumerate(STEPS)]).to_csv(index=False).encode(), "KONSTRUNDA_steps.csv","text/csv")

parts=build_parts(width,depth,height,thickness)
tab1,tab2,tab3,tab4=st.tabs(["Step-by-step assembly","Exploded 3D view","Parts & hardware","CAD export"])

with tab1:
    a,b=st.columns([1.2,2.1],gap="large")
    with a:
        st.subheader("Assembly sequence")
        chosen=st.select_slider("Select instruction step",options=list(range(1,20)),value=st.session_state.current_step,
                                format_func=lambda x:f"{x:02d} · {STEPS[x-1][0]}")
        st.session_state.current_step=chosen
        title,desc,page=STEPS[chosen-1]
        st.markdown(f"### Step {chosen}: {title}")
        st.write(desc)
        st.caption(f"Reference: supplied IKEA manual, {page}")
        st.progress(chosen/19)
        pcol1,pcol2=st.columns(2)
        with pcol1:
            if st.button("← Previous",disabled=chosen==1,use_container_width=True):
                st.session_state.current_step=max(1,chosen-1); st.rerun()
        with pcol2:
            if st.button("Next →",disabled=chosen==19,use_container_width=True):
                st.session_state.current_step=min(19,chosen+1); st.rerun()
        st.markdown("**Parts visible at this stage**")
        for p in parts:
            if p["first"]<=chosen:
                st.write("• "+p["name"])
    with b:
        st.subheader("3D assembly preview")
        st.plotly_chart(make_figure(parts,chosen,False),use_container_width=True,config={"scrollZoom":True,"displaylogo":False})
        st.caption("Drag to rotate · scroll to zoom · double-click to reset. Model geometry is a simplified visual reconstruction.")

with tab2:
    st.subheader("Exploded assembly")
    st.write("All model components are separated for inspection. Upcoming components are shown translucent when a step is selected.")
    st.plotly_chart(make_figure(parts,st.session_state.current_step,True),use_container_width=True,config={"scrollZoom":True,"displaylogo":False})
    st.caption("Exploded offsets are illustrative and do not encode exact IKEA assembly clearances.")

with tab3:
    st.subheader("Component model")
    st.dataframe(pd.DataFrame([{"Component":p["name"],"Type":p["kind"],"Size (mm)": " × ".join(str(round(v,1)) for v in p["size"]),"Introduced at step":p["first"]} for p in parts]),use_container_width=True,hide_index=True)
    st.subheader("Hardware inventory from manual page 3")
    st.dataframe(pd.DataFrame(HARDWARE),use_container_width=True,hide_index=True)
    st.caption("Hardware item numbers and quantities are transcribed from the supplied manual's page 3. Individual fastener locations are schematic.")

def export_cad(parts, folder):
    import cadquery as cq
    assy=cq.Assembly(name="KONSTRUNDA_approx")
    exploded=cq.Assembly(name="KONSTRUNDA_exploded")
    stl_files=[]
    for p in parts:
        sx,sy,sz=p["size"]; cx,cy,cz=p["center"]
        solid=cq.Workplane("XY").box(sx,sy,sz)
        name=re.sub(r"[^A-Za-z0-9_-]+","_",p["name"])
        assy.add(solid,name=name,loc=cq.Location(cq.Vector(cx,cy,cz)))
        ex=p["explode"]
        exploded.add(solid,name=name,loc=cq.Location(cq.Vector(cx+ex[0],cy+ex[1],cz+ex[2])))
        out=Path(folder)/(name+".stl")
        cq.exporters.export(solid,str(out),exportType="STL")
        stl_files.append(out)
    step=Path(folder)/"KONSTRUNDA_assembly.step"
    expstep=Path(folder)/"KONSTRUNDA_exploded.step"
    assy.save(str(step)); exploded.save(str(expstep))
    expstl=Path(folder)/"KONSTRUNDA_exploded.stl"
    try: cq.exporters.export(exploded.toCompound(),str(expstl),exportType="STL")
    except Exception: expstl=None
    return step,expstep,stl_files,expstl

with tab4:
    st.subheader("Export CAD")
    st.write("Create a STEP assembly, exploded STEP, individual component STL files and (if supported by the installed CadQuery version) an exploded STL.")
    st.warning("Exports use the editable placeholder dimensions and simplified solid panels. They are suitable for concept visualisation only until dimensions, joinery and holes are verified.")
    if st.button("Generate STEP + STL package",type="primary",use_container_width=True):
        try:
            with st.spinner("Generating CAD solids and exports..."):
                with tempfile.TemporaryDirectory() as td:
                    step,expstep,stls,expstl=export_cad(parts,td)
                    zpath=Path(td)/"KONSTRUNDA_CAD.zip"
                    with zipfile.ZipFile(zpath,"w",zipfile.ZIP_DEFLATED) as z:
                        z.write(step,step.name); z.write(expstep,expstep.name)
                        for f in stls: z.write(f,f.name)
                        if expstl and expstl.exists(): z.write(expstl,expstl.name)
                    payload=zpath.read_bytes()
            st.success("CAD package generated.")
            st.download_button("⬇ Download STEP + STL ZIP",payload,"KONSTRUNDA_STEP_STL.zip","application/zip",use_container_width=True)
        except Exception as e:
            st.error(f"CAD export failed: {e}")
            st.info("Install the dependencies from requirements.txt. CadQuery installation may be easiest using the included Dockerfile.")

with st.expander("Source interpretation and limitations"):
    st.markdown("""
    - Page 1 shows the completed square stool/cabinet-like product.
    - Page 3 lists six hardware types and quantities, reproduced above.
    - Pages 4–19 show the 19 assembly operations.
    - The PDF does not give a dimensioned orthographic drawing or a complete part drawing set.
    - The 3D model therefore approximates a panel-built box stool. Internal rails, panel dimensions, hole patterns, cam positions, dowel lengths and feet geometry are not fully specified by the manual.
    - Do not use this model for manufacturing, load calculations, safety certification or fit checks without measuring the physical product or obtaining dimensioned part drawings.
    """)
