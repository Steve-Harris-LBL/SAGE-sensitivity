# DATED COPY (oe_20261217) of SAGE sensitivity/_ops/battery_reader_revision_20261010_codex/figure_calendar.py
# original sha256 107febacaeeddd8ba68e210075209122df455ee62208c1f5e1252d97f2310e41
# Changed lines are listed in DATED_COPIES.json (relocate / output / inputs); every other line is the original's.
from pathlib import Path
import csv, json, statistics, hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import os
H=Path(os.environ['OE_FIG_OUT']);C=Path(__file__).resolve().parents[4]  # C = Codes, as the recorded run directories assume
_MODE=os.environ['OE_FIG_INPUTS'];assert _MODE in ('october','oe'),_MODE
S=C/'SAGE sensitivity/_ops/calendar_shape_20261003/v2'
SCORE_FILE=S/'SCREEN_SCORE_20261005.json' if _MODE=='october' else C/'SAGE sensitivity/gp_6100_open_evening_20261215/analysis/SCORE_OPEN_EVENING.json'
score=json.loads(SCORE_FILE.read_text()) if _MODE=='october' else json.loads(SCORE_FILE.read_text(encoding='utf-8'))['shape']
rows=[];sources={}
def mean(run):
    p=C/score['runs'][run]['directory'].replace('SAGE\\SAGE SENSITIVITY','SAGE sensitivity')/('fleet_'+run+'.csv')  # October records name the pre-move folder
    rr=list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
    sources[run]={'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'modules':len(rr)}
    return statistics.mean(min(float(r['lifespan_years']),25) for r in rr)
for w in score['yardstick']:
    if 'rmst_years' not in w:
        assert w['status'] != 'scored'
        continue
    b,a,side=w['background'],w['arm'],w['side']
    base=f'cal_{b}_{a}_source_shape'; baseline=mean(base)
    for kind,var in [('Time exponent','calendar_exponent_ratio'),('Loss at every age','amplitude')]:
        run=f'cal_{b}_{a}_{var}_{side}';value=mean(run)-baseline
        recorded=w['rmst_years']['scale_signed_change'] if var=='amplitude' else w['rmst_years']['coordinates'][var]['signed_change']
        assert abs(value-recorded)<1e-10,(run,value,recorded)
        comp=[x for x in score['comparisons'] if x['background']==b and x['arm']==a and x['from']=='source_shape' and x['to']==f'{var}_{side}']
        assert len(comp)==1
        interval=comp[0]['outcomes']['rmst_years']['interval95']
        rows.append({'background':b,'arm':a,'side':side,'factor':w['factor'],'change_kind':kind,'run':run,'baseline_run':base,'baseline_service_years':baseline,'changed_service_years':baseline+value,'change_years':value,'recorded_change_years':recorded,'interval95':interval})
(H/'FIGURE_DATA.json').write_text(json.dumps({'source_score':str(SCORE_FILE)+('' if _MODE=='october' else ' [shape]'),'score_sha256':hashlib.sha256(SCORE_FILE.read_bytes()).hexdigest(),'rows':rows,'sources':sources,'unavailable_comparisons':[w for w in score['yardstick'] if 'rmst_years' not in w],'scope':'Re-expression of saved comparisons; no new simulation, fitting or bootstrap. Intervals copied from frozen scorer after point estimates recomputed from module records.'},indent=2),encoding='utf-8')
order=[('reference','low','Reference ×0.8'),('reference','high','Reference ×1.25'),('cool_short_low_scales','high','Cool ×1.25'),('warm_long_high_scales','low','Warm ×0.8'),('mixed','low','Mixed ×0.8'),('mixed','high','Mixed ×1.25')]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(1,2,figsize=(7.1,4.0),sharex=True,sharey=True)
for ax,arm in zip(axes,['static','evolving']):
    for kind,color,marker,offset in [('Time exponent','#0072B2','o',-.10),('Loss at every age','#D55E00','s',.10)]:
        vals=[];los=[];his=[]
        for b,side,label in order:
            r=next(r for r in rows if r['arm']==arm and r['background']==b and r['side']==side and r['change_kind']==kind)
            vals.append(r['change_years']);los.append(r['change_years']-r['interval95'][0]);his.append(r['interval95'][1]-r['change_years'])
        ax.errorbar(vals,np.arange(len(order))+offset,xerr=[los,his],fmt=marker,color=color,markersize=5,capsize=2,elinewidth=1,label=kind)
    ax.axvline(0,color='#777777',lw=.8,zorder=0)
    ax.set_title(arm.capitalize()+' prices',fontsize=11)
    ax.set_yticks(range(len(order)),[x[2] for x in order])
    ax.set_xlabel('Change in average service (years)')
    ax.grid(axis='x',alpha=.17);ax.set_xlim(-5.5,6.5)
axes[0].tick_params(axis='y',length=0)
axes[0].invert_yaxis()
axes[1].tick_params(axis='y',length=0)
handles,labels=axes[0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=2,frameon=False,bbox_to_anchor=(.56,.00))
fig.subplots_adjust(left=.20,right=.99,top=.88,bottom=.22,wspace=.17)
fig.savefig(H/'calendar_service_changes.png',dpi=300)
fig.savefig(H/'calendar_service_changes.svg')
print(json.dumps({'plotted_estimates':len(rows),'all_match_saved_score':True,'data':str(H/'FIGURE_DATA.json')}))
