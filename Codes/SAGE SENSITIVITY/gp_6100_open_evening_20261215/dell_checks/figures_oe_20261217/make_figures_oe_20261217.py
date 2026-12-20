# DATED COPY (oe_20261217) of SAGE sensitivity/_ops/claude_response_20261003/make_figures.py
# original sha256 0147e290d23a586db103d8a032f73e0f70b00336653e53507a04e4127697ae77
# Changed lines are listed in DATED_COPIES.json (relocate / output / inputs); every other line is the original's.
"""Read-only archive figures. No fitting or simulator execution."""
from pathlib import Path
import json, hashlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

H=Path(__file__).resolve().parent
S=H.parents[2]
C=S/'gp_6100_total_loss_20260929'
F=C/'fits/first_block_20261003_094347'
import os
_MODE=os.environ['OE_FIG_INPUTS'];assert _MODE in ('october','oe'),_MODE
V=S/'_ops/review_loop2_20261003/verify' if _MODE=='october' else S/'gp_6100_open_evening_20261215/dell_checks/revision_numbers_20261217/runs/v1_new'
O=Path(os.environ['OE_FIG_OUT']);O.mkdir(parents=True,exist_ok=True)
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':200})
colors={'static':'#176582','evolving':'#BC5529'}
manifest={'fit_archive':str(F),'sources':{},'figures':{},'derived':{}}
for p in [C/'DESIGN.json',V/'v1_fleet_table.csv',S/'_ops/review_loop2_20261003/verify/v8_archive_facts.json']:
 manifest['sources'][str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
def save(fig,name,caption):
 fig.savefig(O/(name+'.png'),bbox_inches='tight',facecolor='white')
 fig.savefig(O/(name+'.pdf'),bbox_inches='tight',facecolor='white')
 plt.close(fig);manifest['figures'][name]=caption

responses=[('rmst','Restricted service time (years)'),('p05','Fifth-percentile time (years)'),('sd','Within-fleet SD (years)'),('logR','Log mean revenue'),('frac_op','Operating share'),('logRPSY','Log revenue per service year')]
fig,axs=plt.subplots(3,2,figsize=(7.0,8.3),layout='constrained')
parity=[]
for panel,(ax,(r,label)) in enumerate(zip(axs.flat,responses)):
 vals=[]
 for arm in colors:
  p=F/f'fit_{arm}_{r}_final.json';d=load(p);hp=d['held_pred'];y=np.array(hp['y']);m=np.array(hp['m']);vals.extend(y);vals.extend(m)
  ax.scatter(y,m,s=13,alpha=.75,c=colors[arm],label=arm.capitalize(),edgecolors='none')
  parity.extend([{'arm':arm,'response':r,'observed':float(a),'predicted':float(b)} for a,b in zip(y,m)])
  manifest['sources'][str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
 lo,hi=min(vals),max(vals);ax.plot([lo,hi],[lo,hi],color='.45',ls='--',lw=.8)
 ax.set(xlabel='Simulator',ylabel='GP mean',title=f'({chr(97+panel)}) {label}')
 if r in ['rmst','p05']:ax.axhline(25,color='.5',lw=.6,ls=':')
 if r=='frac_op':
  for v in [0,1]:ax.axhline(v,color='.5',lw=.6,ls=':')
axs[0,0].legend(frameon=False,fontsize=8)
pd.DataFrame(parity).to_csv(O/'parity_source.csv',index=False)
save(fig,'figure1_validation','Sixty holdouts per arm and response. Dashed diagonal is exact agreement; dotted lines are upper/lower physical bounds where applicable. Log responses stay on the fitted log scale. These are the original fits, not the pending strict refit. SD and operating-share sensitivity interpretations remain diagnostic.')

labels={'calendar_loss_scale':'Calendar loss scale','container_baseline':'Container temperature','cycle_exponent':'Cycling exponent','cycle_anchor_ratio':'Cycling anchor ratio','num_discharge_hours':'Discharge duration','vertical_temp_gradient_C':'Rack gradient','degradation_price_ratio':'Degradation price ratio','sigma_manufacturing_quality':'Manufacturing spread','cycle_depth_slope':'Depth-slope multiplier','eta_bol':'Efficiency'}
fig,axs=plt.subplots(1,2,figsize=(7.2,4.7),sharey=True,layout='constrained');rows=[]
for ax,arm in zip(axs,colors):
 e=load(F/f'effects_{arm}_rmst.json')['params'];r={p['name']:p for p in load(F/f'ranks_marcus_{arm}_rmst.json')['parameters']}
 for i,k in enumerate(labels):
  a=r[k]['posterior_expected_absolute_effect'];b=e[k]['ranking_stat_mean_abs_per_range']
  ax.plot([b,a],[i,i],color='.7',lw=1)
  ax.scatter(b,i,marker='o',s=26,facecolors='white',edgecolors=colors[arm],label='Absolute effect of posterior mean (8,192 settings)' if i==0 else None)
  ax.scatter(a,i,marker='s',s=22,c=colors[arm],label='Posterior expected absolute effect (128 settings)' if i==0 else None)
  rows.append({'arm':arm,'coordinate':k,'expected_absolute_effect':a,'absolute_mean_effect':b,'rank_low':r[k]['rank_interval'][0],'rank_high':r[k]['rank_interval'][1]})
 ax.set(xscale='log',xlabel='Effect (years; logarithmic axis)',title=arm.capitalize());ax.grid(axis='x',alpha=.2)
axs[0].set_yticks(range(10),list(labels.values()));axs[0].invert_yaxis()
handles,legendlabels=axs[1].get_legend_handles_labels()
fig.legend(handles,legendlabels,loc='outside lower center',fontsize=8,frameon=False)
pd.DataFrame(rows).to_csv(O/'effect_comparison_source.csv',index=False)
save(fig,'figure2_effects','Restricted service-time effects under the two statistics. Squares include posterior slope uncertainty (128 settings, 200 joint draws); circles use the posterior mean (8192 settings). Integration sets differ, so connecting lines are descriptive, not an exact decomposition of uncertainty. Table 3 supplies conditional rank intervals, not effect intervals. Lower ranks are unresolved.')

t=pd.read_csv(V/'v1_fleet_table.csv');tr=t[t.role=='tr'];a=tr[tr.arm=='static'].sort_values('index');b=tr[tr.arm=='evolving'].sort_values('index')
assert len(a)==len(b)==600 and np.array_equal(a['index'],b['index'])
diff=b.rmst_years.to_numpy()-a.rmst_years.to_numpy();rev=(b.mean_revenue_usd.to_numpy()-a.mean_revenue_usd.to_numpy())/1000
pd.DataFrame({'index':a['index'].to_numpy(),'service_difference_years':diff,'revenue_difference_thousand_usd':rev}).to_csv(O/'paired_source.csv',index=False)
manifest['derived']['negative_service_pairs']=int((diff< -1e-12).sum());manifest['derived']['positive_service_pairs']=int((diff>1e-12).sum());manifest['derived']['zero_service_pairs']=int((abs(diff)<=1e-12).sum())
fig,axs=plt.subplots(1,2,figsize=(7.2,3.0),layout='constrained')
for ax,x,label in zip(axs,[diff,rev],['Service difference (years)','Revenue difference ($ thousands/module)']):
 ax.hist(x,bins=28,color=colors['evolving'],alpha=.85);ax.axvline(0,c='.2',lw=.9);ax.set(xlabel=label,ylabel='Paired settings')
axs[0].text(.47,.94,'88 exact zeros\nin the bin containing 0',transform=axs[0].transAxes,ha='left',va='top',fontsize=8)
save(fig,'figure3_pairs','Evolving minus static differences at all 600 paired training settings. Distributions describe the declared parameter experiment, not sampling confidence intervals or causal effects of solar growth alone.')

design={p['name']:p['coordinates'] for p in load(C/'DESIGN.json')['points']}
tr=tr.copy()
for k in ['calendar_loss_scale','container_baseline','cycle_exponent','cycle_anchor_ratio']:tr[k]=[design[n][k] for n in tr.point]
fig,axs=plt.subplots(2,4,figsize=(8,4.7),sharey=True,layout='constrained')
for row,arm in enumerate(colors):
 z=tr[tr.arm==arm]
 for col,k in enumerate(['calendar_loss_scale','container_baseline','cycle_exponent','cycle_anchor_ratio']):
  ax=axs[row,col];sc=ax.scatter(z[k],z.rmst_years,c=z.frac_operating_at_horizon,s=6,cmap='viridis',vmin=0,vmax=1,alpha=.75)
  if k in ['calendar_loss_scale','cycle_anchor_ratio']:
   ax.set_xscale('log');ax.set_xticks([.5,1,2],['0.5','1','2']);ax.set_xticks([],minor=True)
  ax.axhline(25,c='.4',lw=.6,ls=':');ax.set_xlabel(labels[k]);ax.set_ylim(0,26)
  if col==0:ax.set_ylabel(arm.capitalize()+'\nService time (years)')
fig.colorbar(sc,ax=axs,shrink=.8,label='Share operating at 25 years')
tr.to_csv(O/'response_projection_source.csv',index=False)
save(fig,'figureS1_response_projections','All 600 training settings per arm, projected onto each leading coordinate and colored by operating share at the horizon. Other inputs vary simultaneously; these are observed-response projections, not controlled response curves or an identified multivariate censoring boundary.')
(O/'figure_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(json.dumps(manifest['derived']))
