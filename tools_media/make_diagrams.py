"""Draw the three diagrams used in the guide.   python tools_media/make_diagrams.py"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import os
O=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","docs","images")+os.sep
def box(ax,x,y,w,h,t,c="#dbeafe",ec="#1e3a8a",fs=11,bold=False):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.02,rounding_size=0.08",fc=c,ec=ec,lw=1.6))
    ax.text(x+w/2,y+h/2,t,ha="center",va="center",fontsize=fs,fontweight="bold" if bold else "normal")
def arr(ax,x1,y1,x2,y2,t="",c="#111",both=False,off=0.18):
    ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle="<|-|>" if both else "-|>",mutation_scale=18,lw=2,color=c))
    if t: ax.text((x1+x2)/2,(y1+y2)/2+off,t,ha="center",fontsize=9.5,color=c)
# 1 link diagram
fig,ax=plt.subplots(figsize=(10,4.2)); ax.set_xlim(0,10); ax.set_ylim(0,4.2); ax.axis("off")
box(ax,0.2,0.6,2.0,3.0,"PC\n(Python program)",c="#e0f2fe",bold=True,fs=11)
box(ax,7.8,0.6,2.0,3.0,"Radar board\nIWR6843 AOP",c="#fef3c7",ec="#92400e",bold=True,fs=11)
arr(ax,2.35,2.8,7.65,2.8,"CLI port  -  115200 baud  -  text commands",c="#1d4ed8")
arr(ax,7.65,1.2,2.35,1.2,"DATA port  -  921600 baud  -  binary frames",c="#b91c1c",off=-0.38)
ax.text(5,3.55,"PC sends the settings",ha="center",fontsize=10,color="#1d4ed8",style="italic")
ax.text(5,0.45,"Radar sends results 10-20 times every second",ha="center",fontsize=10,color="#b91c1c",style="italic")
fig.savefig(O+"fig_link.png",dpi=170,bbox_inches="tight"); plt.close(fig)
# 2 frame layout
fig,ax=plt.subplots(figsize=(10,3.6)); ax.set_xlim(0,10); ax.set_ylim(0,3.6); ax.axis("off")
parts=[("Magic word\n8 bytes\n02 01 04 03\n06 05 08 07","#fde68a",1.7),("Header\n32 bytes\nlength, frame no.,\n#points, #TLVs","#bfdbfe",1.9),("TLV 1\ntype + length\n+ data\n(point cloud)","#bbf7d0",1.8),("TLV 2\ntype + length\n+ data\n(tracks)","#bbf7d0",1.8),("...","#f3f4f6",0.6),("Padding\nto a multiple\nof 32 bytes","#e5e7eb",1.5)]
x=0.2
for t,c,w in parts:
    box(ax,x,0.8,w-0.1,2.0,t,c=c,fs=9.5); x+=w
ax.annotate("",xy=(0.2,0.55),xytext=(9.5,0.55),arrowprops=dict(arrowstyle="<->",lw=1.5))
ax.text(4.85,0.2,"ONE packet = ONE frame (the radar sends this over and over)",ha="center",fontsize=10)
fig.savefig(O+"fig_frame.png",dpi=170,bbox_inches="tight"); plt.close(fig)
# 3 pipeline
fig,ax=plt.subplots(figsize=(10,3.4)); ax.set_xlim(0,10); ax.set_ylim(0,3.4); ax.axis("off")
st=[("1. Link\nread bytes\nfrom COM port","radar_link.py","#e0f2fe"),("2. Parser\nbytes -> Frame\n(x, y, z, SNR)","tlv.py","#dcfce7"),("3. Queue\nreader thread ->\nGUI thread","viewer.py","#fef9c3"),("4. View\n3D points +\ntrack markers","viewer.py","#fce7f3")]
for i,(t,f,c) in enumerate(st):
    x=0.2+i*2.5; box(ax,x,0.9,2.0,1.9,t,c=c,fs=10.5); ax.text(x+1.0,0.55,f,ha="center",fontsize=9,family="monospace",color="#444")
    if i<3: arr(ax,x+2.05,1.85,x+2.45,1.85)
fig.savefig(O+"fig_pipeline.png",dpi=170,bbox_inches="tight"); plt.close(fig)
