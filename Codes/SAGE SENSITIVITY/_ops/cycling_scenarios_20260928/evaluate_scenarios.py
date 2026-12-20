"""Design-only Gasper cycling scenarios. No fleet run, fit, or live-model write.

Computes curves through the GasperLongTerm class extracted from the frozen
calibrated production notebook. The vector formula is independently checked
against that class. Coordinates are scenario assumptions, not uncertainties
estimated from experiments or a distribution of BESS populations.
"""
from __future__ import annotations
import ast
import csv
import hashlib
import itertools
import json
import math
import platform
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.optimize import brentq
from cycling_coordinates import to_overrides, assert_screen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REV = ROOT / 'SAGE_model_revision_20260927'
BASE = REV / 'asus_calibration_20260927_tol3e-4/calibrated_baseline'
FREF, DREF, CREF = 1000.0, 0.60, 0.20
BOUNDS = {'cycle_anchor_ratio': [0.5, 2.0], 'cycle_exponent': [0.5, 1.5],
          'cycle_depth_slope': [0.5, 1.25], 'cycle_rate_slope': [0.5, 2.0]}
LOG = {'cycle_anchor_ratio', 'cycle_rate_slope'}

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def dump(name, obj):
    (HERE / name).write_text(json.dumps(obj, indent=2, allow_nan=False, default=lambda x:x.item()), encoding='utf-8')

def table(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def parameters():
    with (BASE/'sage_params.csv').open(encoding='utf-8-sig', newline='') as f:
        return {r[0]: float(r[2]) for r in csv.reader(f)
                if r and r[0] in ('gasper_a0','gasper_a1','gasper_a2','gasper_beta','cycle_loss_scale')}

SOURCE = parameters()
A0, A1, A2, BETA = (SOURCE['gasper_'+s] for s in ('a0','a1','a2','beta'))
XREF = math.exp(DREF**2 * CREF**3)
AREF = A0+A1*DREF+A2*XREF
QREF = (AREF*FREF)**BETA

def production_class():
    nb = json.loads((BASE/'SAGE.ipynb').read_text(encoding='utf-8'))
    found = []
    for cell in nb['cells']:
        if cell.get('cell_type') != 'code': continue
        src = ''.join(cell['source'])
        try: tree = ast.parse(src)
        except SyntaxError: continue
        found.extend(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'GasperLongTerm')
    assert len(found) == 1, len(found)
    code = ast.Module(body=[found[0]], type_ignores=[])
    ns = {'math':math, 'dataclass':dataclass, 'Any':Any, '__name__':__name__}
    exec(compile(ast.fix_missing_locations(code), str(BASE/'SAGE.ipynb'), 'exec'), ns)
    return ns['GasperLongTerm']

LAW = production_class()
REFERENCE = {'cycle_anchor_ratio':1.0, 'cycle_exponent':BETA,
             'cycle_depth_slope':1.0, 'cycle_rate_slope':1.0}

def overrides(coords):
    """Exact coordinate map, preserving the source coefficient gauge.

    Q = M*Qref*(abs(g(D,C))/Aref * F/Fref)**beta at constant stress.
    Common coefficient scaling is intentionally not another free coordinate.
    """
    return to_overrides(coords,SOURCE,enforce_bounds=False)

def signed(o,d,c):
    return o['gasper_a0']+o['gasper_a1']*d+o['gasper_a2']*np.exp(d*d*c**3)

def response(o,f,d,c):
    return o['cycle_loss_scale']*(np.abs(signed(o,d,c))*np.asarray(f))**o['gasper_beta']

def curve(o,f,d=DREF,c=CREF):
    law = LAW.from_params(o)
    return np.array([law.advance(0.,float(x),float(d),float(c),1.) for x in f])

def main():
    assert AREF>0
    metrics, checks, output_rows, registry = {}, {}, [], []
    def metric(key,value,definition,unit='dimensionless',condition='design calculation, quality=1'):
        value=float(value);metrics[key]=value
        assumed = key in ('reference_fec','reference_depth','reference_crate') or key.endswith(('_low','_high'))
        origin = 'assumed' if assumed else ('retrieved' if key=='source_exponent' else 'computed')
        registry.append({'id':'gasscen_'+key+'_20260928','value':repr(value),'units':unit,
                         'definition':definition,'operating_condition':condition,
                         'outline_location':'Sensitivity design proposal, not a manuscript result',
                         'provenance_class':origin,'computing_script':str(Path(__file__).relative_to(ROOT)),
                         'output_file':str((HERE/'results.json').relative_to(ROOT)),
                         'source':str((BASE/'sage_params.csv').relative_to(ROOT)),
                         'verified_at_source':'yes' if key=='source_exponent' else 'no','traced':'yes','description_checked':'yes',
                         'date_computed':'2026-09-28','note':'DELL-17. Exact normalized-law calculation; scenario bounds are declared choices, not BESS uncertainty or fitted confidence intervals.'})
    for name,value in [('reference_fec',FREF),('reference_depth',DREF),('reference_crate',CREF),('reference_loss',QREF),('source_exponent',BETA)]:
        metric(name,value,'Reference convention or calculated source loss: '+name)
    for name,bnd in BOUNDS.items():
        for label,value in zip(('low','high'),bnd):
            metric(name+'_'+label,value,'Proposed scenario bound (assumed, not empirical): '+name)

    cases=[('source',REFERENCE)]
    cases += [(f'corner_{i:02d}',dict(zip(BOUNDS,v))) for i,v in enumerate(itertools.product(*BOUNDS.values()))]
    coeff=[]
    Ds=np.linspace(0.28,0.90,125)[:,None];Cs=np.linspace(0,0.20,61)[None,:]
    constant_errors=[];anchors=[];split_errors=[];valid_losses=[];min_signed=[];roots=[]
    for name,co in cases:
        o=overrides(co);law=LAW.from_params(o)
        coeff.append({'scenario':name,**co,**o})
        anchor=law.advance(0,FREF,DREF,CREF,1.)
        anchors.append(abs(anchor/(co['cycle_anchor_ratio']*QREF)-1))
        grid=signed(o,Ds,Cs);min_signed.append(float(grid.min()))
        root=brentq(lambda d:float(signed(o,d,0)),0,1) if float(signed(o,0,0))<0 else None
        if root is not None:roots.append(root)
        f=np.linspace(0,10000,201);q=curve(o,f)
        assert np.isfinite(q).all() and np.all(np.diff(q)>=0)
        for F,D,C in [(100,0.05,0.2),(1000,0.28,0),(4000,0.6,0.15),(8000,0.9,0.2)]:
            direct=law.advance(0,F,D,C,1.)
            form=float(response(o,F,D,C))
            constant_errors.append(abs(direct-form)/max(direct,1e-300))
            split=law.advance(law.advance(0,F*.37,D,C,1.),F*.63,D,C,1.)
            split_errors.append(abs(split-direct)/max(direct,1e-300))
        for F in (1000,4000):
            metric(name+f'_q{F}',law.advance(0,F,DREF,CREF,1.),f'{name}: fractional pure cycling loss at {F} EFC, D=0.6, C=0.2','fraction')
        for F,y in zip(f,q):
            output_rows.append({'scenario':name,'curve':'throughput','x':F,'depth':DREF,'crate':CREF,'fec':F,'cycle_loss':y})
        full=law.advance(0,10000,.9,.2,1.)
        valid_losses.append(full)
        # Damage beyond the retirement threshold is diagnostic extrapolation, not a surviving battery.
    checks['source_coefficients_exact']=overrides(REFERENCE)==SOURCE
    checks['max_anchor_relative_error']=max(anchors)
    checks['max_production_formula_relative_error']=max(constant_errors)
    checks['max_split_step_relative_error']=max(split_errors)
    checks['all_corners_positive_in_screen_box']=min(min_signed)>0
    metric('min_signed_screen',min(min_signed),'Minimum signed rate over all proposal corners, D=0.28..0.90 and C=0..0.20','EFC^-1')
    metric('max_zero_depth',max(roots),'Largest zero depth at C=0 among the selected corners and source; diagnostic, not a physical threshold','SOC fraction')
    metric('source_zero_depth',brentq(lambda d:float(signed(SOURCE,d,0)),0,1),'Source author-code signed-rate zero at C=0','SOC fraction')
    broad=overrides({**REFERENCE,'cycle_depth_slope':2.})
    metric('rejected_broad_depth_zero',brentq(lambda d:float(signed(broad,d,0)),0,1),'Depth-slope multiplier 2 introduces a rate minimum within the full-dispatch screening depth range; excluded from proposal','SOC fraction')
    checks['broad_depth_fails_screen']=float(signed(broad,.28,0))<0
    checks['source_fails_blanket_positive_signed_rate']=float(signed(SOURCE,0,0))<0
    checks['analytic_corner_screen']=all(assert_screen(overrides(co))>0 for _,co in cases)
    rng=np.random.default_rng(20260928)
    errors=[]
    for u in rng.random((1024,4)):
        co={k:(lo*(hi/lo)**v if k in LOG else lo+(hi-lo)*v) for (k,(lo,hi)),v in zip(BOUNDS.items(),u)}
        o=to_overrides(co,SOURCE);assert_screen(o)
        errors.append(abs(LAW.from_params(o).advance(0,FREF,DREF,CREF,1)/(QREF*co['cycle_anchor_ratio'])-1))
    checks['interior_anchor_max_error']=max(errors)
    invalid_refused=[]
    for bad in ({**REFERENCE,'cycle_exponent':0},{**REFERENCE,'cycle_anchor_ratio':-1},{**REFERENCE,'cycle_depth_slope':2},{**REFERENCE,'cycle_rate_slope':float('nan')}):
        try:to_overrides(bad,SOURCE)
        except ValueError:invalid_refused.append(True)
        else:invalid_refused.append(False)
    checks['invalid_coordinates_refused']=all(invalid_refused)
    assert checks['invalid_coordinates_refused'] and max(errors)<1e-12

    # Response effect of rate coefficient only; compare extrema while M,b,d are fixed.
    rate_changes=[]
    for b,d in itertools.product(BOUNDS['cycle_exponent'],BOUNDS['cycle_depth_slope']):
        lo=overrides({**REFERENCE,'cycle_exponent':b,'cycle_depth_slope':d,'cycle_rate_slope':.5})
        hi=overrides({**REFERENCE,'cycle_exponent':b,'cycle_depth_slope':d,'cycle_rate_slope':2.})
        rate_changes.append(float(np.max(np.abs(response(hi,FREF,Ds,Cs)/response(lo,FREF,Ds,Cs)-1))))
    metric('max_rate_only_fraction_change',max(rate_changes),'Largest relative loss change between rate-slope multipliers 0.5 and 2 at fixed other coordinates, across exponent/depth corners, D=0.28..0.90 C=0..0.20','fraction')

    # An independent variable-stress control on the production advance method.
    history=[(30.,.32,.12),(25.,.6,.15),(50.,.85,.18),(2.,.08,.10)]*10
    h=[]
    for m in (.5,1,2):
        law=LAW.from_params(overrides({**REFERENCE,'cycle_anchor_ratio':m}))
        loss=0.
        for df,d,c in history: loss=law.advance(loss,df,d,c,1.)
        h.append(loss)
    checks['variable_history_amplitude_error']=max(abs(h[0]/h[1]-.5),abs(h[2]/h[1]-2.))

    # Nominal full-dispatch envelope from the frozen bundle and existing eta co-set.
    sys.path.insert(0,str(ROOT));import sage_feasible_region as fr
    bvals={}
    with (BASE/'sage_params.csv').open(encoding='utf-8-sig') as f:
        for r in csv.reader(f):
            if r and r[0] in ('P_dis','P_ch','capacity_kwh','eta_discharge_bol','eta_discharge_eol','SoH_EOL','SoC_max_BOL','SoC_min_BOL'):
                bvals[r[0]]=float(r[2])
    assert bvals['capacity_kwh']==fr.CAPACITY_KWH and bvals['P_dis']==fr.P_DIS
    mindepth=min(2*bvals['P_dis']/(eta*fr.coset_capacity_kwh(eta)) for eta in np.linspace(.92,.97,201))
    maxcrate=max(bvals['P_dis']/((eta-.05)*fr.coset_capacity_kwh(eta)) for eta in np.linspace(.92,.97,201))
    metric('nominal_full_dispatch_min_depth',mindepth,'Minimum nominal fresh full two-hour discharge SOC swing over eta co-set; not a guarantee under curtailment','SOC fraction')
    metric('nominal_max_crate',maxcrate,'Maximum nameplate-normalized discharge rate at EOL over eta co-set at rated power; bound on mean active-leg rate under that power convention','h^-1')
    checks['screen_covers_nominal_full_dispatch']=mindepth>.28 and maxcrate<.20

    verdicts={
      'P1':checks['source_coefficients_exact'] and max(constant_errors)<1e-12,
      'P2':max(anchors)<1e-12,
      'P3':max(split_errors)<1e-12 and checks['variable_history_amplitude_error']<1e-12,
      'P4':checks['all_corners_positive_in_screen_box'] and checks['broad_depth_fails_screen'] and checks['source_fails_blanket_positive_signed_rate'],
      'P5':max(rate_changes)<.02}
    # A failed scientific prediction is a result, not an exception that discards it.
    # Algebraic/implementation controls must still pass before the proposal is used.
    assert all(verdicts[k] for k in ('P1','P2','P3','P4')), verdicts
    table('scenario_coefficients.csv',coeff)
    table('curve_source.csv',output_rows)
    dump('scenario_definition.json',{'status':'PROPOSAL_NOT_CAMPAIGN_AUTHORIZATION','assumptions_not_confidence_intervals':True,
        'reference':{'fec':FREF,'depth':DREF,'crate':CREF,'loss':QREF},'baseline_coordinates':REFERENCE,
        'coordinates':{k:{'bounds':v,'distribution':'log-uniform' if k in LOG else 'uniform','ruled':False} for k,v in BOUNDS.items()},
        'screen':{'depth':[.28,.90],'crate':[0,.20],'basis':'nominal full-dispatch envelope; outside exposures must be separately logged, not clipped'},
        'source_parameters':SOURCE,'mapping_function':'cycling_coordinates.to_overrides',
        'no_other_amplitude_coordinate':True,'final_launch_hold':True})
    dump('results.json',{'machine':platform.node(),'metrics':metrics,'checks':checks,'predictions':{k:'HELD' if v else 'FAILED' for k,v in verdicts.items()},
        'limitations':['No simulated fleets or fitted GP results.','Source absolute-value notch remains below screening depths.','No empirical transferability bounds.','Full-dispatch envelope is not a guarantee for partial days or curtailment.','Loss extrapolation past retirement is not surviving capacity.']})
    dump('registry_rows.json',registry)

    colors=['#0072B2','#222222','#D55E00'];styles=['--','-','-.']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    fig,axs=plt.subplots(2,2,figsize=(11,8.5))
    F=np.linspace(0,5000,151)
    panels=[('cycle_anchor_ratio',[.5,1,2],'A. Overall damage','Loss ratio'),
            ('cycle_exponent',[.5,BETA,1.5],'B. Accumulation exponent','Exponent'),
            ('cycle_depth_slope',[.5,1,1.25],'C. Depth dependence','Depth slope'),
            ('cycle_rate_slope',[.5,1,2],'D. Rate dependence','Rate slope')]
    more=[]
    for ax,(key,values,title,label) in zip(axs.ravel(),panels):
        for v,col,ls in zip(values,colors,styles):
            o=overrides({**REFERENCE,key:v})
            if key in ('cycle_anchor_ratio','cycle_exponent'):
                x=F;y=curve(o,x)*100;xlabel='Equivalent full cycles';ylabel='Pure cycling loss (% initial capacity)'
                depths=np.full(len(x),DREF);crates=np.full(len(x),CREF);fs=x
            elif key=='cycle_depth_slope':
                x=np.linspace(0,.9,181);y=np.array([LAW.from_params(o).advance(0,FREF,float(d),CREF,1.) for d in x])*100
                xlabel='Cycle depth (SOC fraction)';ylabel='Loss at 1,000 EFC (%)';depths=x;crates=np.full(len(x),CREF);fs=np.full(len(x),FREF)
            else:
                x=np.linspace(0,1,181);y=np.array([LAW.from_params(o).advance(0,FREF,DREF,float(c),1.) for c in x])*100
                xlabel='C-rate (nameplate basis)';ylabel='Loss at 1,000 EFC (%)';depths=np.full(len(x),DREF);crates=x;fs=np.full(len(x),FREF)
            ax.plot(x,y,color=col,ls=ls,lw=2,label=f'{label} {v:.3g}')
            more += [{'scenario':key+':'+str(v),'curve':key,'x':xx,'depth':dd,'crate':cc,'fec':ff,'cycle_loss':yy/100} for xx,dd,cc,ff,yy in zip(x,depths,crates,fs,y)]
        ax.set(title=title,xlabel=xlabel,ylabel=ylabel);ax.grid(alpha=.2);ax.legend(frameon=False,fontsize=9,loc='upper left')
        if key in ('cycle_anchor_ratio','cycle_exponent'):ax.axvline(FREF,color='#777777',lw=.8,ls=':')
        if key=='cycle_depth_slope':
            ax.axvspan(0,.28,color='#cccccc',alpha=.35);ax.axvline(DREF,color='#777777',lw=.8,ls=':')
            ax.text(.03,.97,'Gray: outside full-dispatch screen',transform=ax.transAxes,va='top',fontsize=8)
            ax.legend(frameon=False,fontsize=9,loc='lower right')
        if key=='cycle_rate_slope':
            ax.axvspan(0,.2,color='#dddddd',alpha=.5);ax.axvline(CREF,color='#777777',lw=.8,ls=':')
            ax.text(.03,.97,'Gray: low-rate screening region',transform=ax.transAxes,va='top',fontsize=8)
            ax.legend(frameon=False,fontsize=9,loc='lower right')
    fig.suptitle('Gasper functional form: four explicit sensitivity scenarios',fontsize=16,y=.985)
    fig.text(.5,.94,'Black = source case. Reference: 1,000 EFC, 60% depth, 0.2C. One coordinate varied at a time.',ha='center',fontsize=10)
    fig.text(.5,.02,'Declared scenarios, not BESS uncertainty intervals. Pure cycling loss only; calendar loss and fleet variability are excluded.',ha='center',fontsize=9)
    fig.tight_layout(rect=[0,.05,1,.92]);fig.savefig(HERE/'cycling_scenarios.png',dpi=180);fig.savefig(HERE/'cycling_scenarios.svg');plt.close(fig)
    table('figure_source.csv',more)
    files=[BASE/'SAGE.ipynb',BASE/'sage_params.csv',REV/'sources/blast_lfp_gr_SonyMurata3Ah_2018.py',REV/'sources/gasper2022.pdf',ROOT/'sage_feasible_region.py',Path(__file__),HERE/'cycling_coordinates.py',HERE/'PREDICTIONS.md']
    dump('manifest.json',{'machine':platform.node(),'python':sys.version,'numpy':np.__version__,
        'inputs':{str(p.relative_to(ROOT)):sha(p) for p in files},'scope':'Design-only computations; no live file modified'})
    print(json.dumps({'reference_loss':QREF,'metrics':{k:v for k,v in metrics.items() if k in ('source_zero_depth','max_zero_depth','rejected_broad_depth_zero','max_rate_only_fraction_change','nominal_full_dispatch_min_depth','nominal_max_crate')},'checks':checks,'predictions':verdicts,'registry_rows':len(registry)},indent=2,default=lambda x:x.item()))

if __name__=='__main__':main()
