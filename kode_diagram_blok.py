"""Diagram blok kontrol rasio & cascade (matplotlib)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle
plt.rcParams.update({"font.size":10})

def box(ax,x,y,w,h,txt,fc="#eaf2fb",ec="#1f4e79"):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.02,rounding_size=0.04",
                fc=fc,ec=ec,lw=1.6))
    ax.text(x+w/2,y+h/2,txt,ha="center",va="center",fontsize=9.5)
def arr(ax,x1,y1,x2,y2,txt=None,off=0.12):
    ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle="-|>",mutation_scale=14,
                lw=1.5,color="#333"))
    if txt: ax.text((x1+x2)/2,(y1+y2)/2+off,txt,ha="center",fontsize=8.5,color="#333")
def summ(ax,x,y,r=0.13,signs=("+","-")):
    ax.add_patch(Circle((x,y),r,fc="white",ec="#333",lw=1.5))
    ax.text(x,y,"\u03a3",ha="center",va="center",fontsize=11)
    ax.text(x-r-0.05,y+r+0.02,signs[0],fontsize=10)
    ax.text(x-0.02,y-r-0.18,signs[1],fontsize=10)

# ---------- Sistem 1: Kontrol Rasio ----------
fig,ax=plt.subplots(figsize=(9.2,3.5)); ax.set_xlim(0,11); ax.set_ylim(0,4); ax.axis("off")
ax.text(5.5,3.8,"Diagram Blok Sistem Kontrol Rasio (Blending Air + Bahan Kimia)",
        ha="center",fontsize=11,fontweight="bold")
# wild stream = AIR
box(ax,0.2,2.6,1.5,0.7,"Sensor Air\n(FT-air)",fc="#fdecea",ec="#c0392b")
box(ax,2.2,2.6,1.6,0.7,"Ratio Station\nSP = R x F_air",fc="#fef9e7",ec="#b7950b")
arr(ax,1.7,2.95,2.2,2.95,"F_air")
# air ke mixer (garis bawah)
arr(ax,1.0,2.6,1.0,1.2); arr(ax,1.0,1.2,2.4,1.2,"Air")
summ(ax,4.6,2.95)
arr(ax,3.8,2.95,4.47,2.95,"SP kimia")
box(ax,5.2,2.6,1.5,0.7,"PI Dosing\nFlow Ctrl (FC)",fc="#eaf2fb",ec="#1f4e79")
arr(ax,4.73,2.95,5.2,2.95,"e")
box(ax,7.2,2.6,1.6,0.7,"Pompa Dosing\n+ Aliran Kimia",fc="#eafaf1",ec="#2e7d32")
arr(ax,6.7,2.95,7.2,2.95,"u")
arr(ax,8.8,2.95,10.4,2.95,"F_kimia")
# titik blending
box(ax,2.4,0.85,1.4,0.7,"Static Mixer\n/ Tangki",fc="#f4ecf7",ec="#8e44ad")
arr(ax,9.6,2.6,9.6,0.6); arr(ax,9.6,0.6,3.8,0.6); arr(ax,3.1,0.85,3.1,0.6)
ax.text(6.7,0.42,"larutan kerja (konsentrasi tetap)",ha="center",fontsize=8.5)
# feedback FT-kimia
box(ax,7.4,1.5,1.3,0.6,"FT-kimia",fc="#fdecea",ec="#c0392b")
arr(ax,9.2,2.6,9.2,1.8); arr(ax,9.2,1.8,8.7,1.8)
arr(ax,7.4,1.8,4.6,1.8); arr(ax,4.6,1.8,4.6,2.82,"F_kimia (ukur)")
plt.tight_layout(); plt.savefig("figs/s1_blok.png",dpi=130); plt.close()

# ---------- Sistem 2: Cascade ----------
fig,ax=plt.subplots(figsize=(9.6,3.2)); ax.set_xlim(0,12); ax.set_ylim(0,3.6); ax.axis("off")
ax.text(6,3.35,"Diagram Blok Sistem Kontrol Cascade (Heat Exchanger)",
        ha="center",fontsize=11,fontweight="bold")
summ(ax,1.0,2.2)                 # outer summing
arr(ax,0.3,2.2,0.87,2.2,"SP suhu")
box(ax,1.5,1.85,1.5,0.7,"Master PI\n(suhu)",fc="#eaf2fb",ec="#1f4e79")
arr(ax,1.13,2.2,1.5,2.2,"e1")
summ(ax,3.55,2.2)                # inner summing
arr(ax,3.0,2.2,3.42,2.2,"SP flow")
box(ax,4.05,1.85,1.5,0.7,"Slave PI\n(flow)",fc="#e8f6f3",ec="#117a65")
arr(ax,3.68,2.2,4.05,2.2,"e2")
box(ax,6.05,1.85,1.5,0.7,"Valve +\nFlow (G2)",fc="#eafaf1",ec="#2e7d32")
arr(ax,5.55,2.2,6.05,2.2,"u")
# gangguan
ax.add_patch(Circle((8.0,2.2),0.13,fc="white",ec="#333",lw=1.5))
ax.text(8.0,2.2,"+",ha="center",va="center",fontsize=11)
arr(ax,7.55,2.2,7.87,2.2)
ax.annotate("gangguan\nsteam (d)",xy=(8.0,2.33),xytext=(8.0,3.0),ha="center",fontsize=8.5,
            arrowprops=dict(arrowstyle="-|>",color="#c0392b",lw=1.4),color="#c0392b")
box(ax,8.6,1.85,1.6,0.7,"Proses Suhu\n(G1)",fc="#fef5e7",ec="#b9770e")
arr(ax,8.13,2.2,8.6,2.2,"flow")
arr(ax,10.2,2.2,11.6,2.2,"suhu")
# inner feedback
arr(ax,7.7,1.85,7.7,1.1); arr(ax,7.7,1.1,3.55,1.1); arr(ax,3.55,1.1,3.55,2.07,"flow (ukur)")
# outer feedback
arr(ax,10.9,1.85,10.9,0.5); arr(ax,10.9,0.5,1.0,0.5); arr(ax,1.0,0.5,1.0,2.07,"suhu (ukur)")
plt.tight_layout(); plt.savefig("figs/s2_blok.png",dpi=130); plt.close()
print("blok ok")
