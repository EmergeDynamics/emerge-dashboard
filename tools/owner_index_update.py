# Owner Household Cost Index (Emerge): recompute all six area views and rewrite the card's JSON.
# Usage: python3 owner_index_update.py PAGE_IN PAGE_OUT   (changes only the dashboard-data JSON)
import json,re,sys
# ---------- INPUTS: update these, then run ----------
MONTH='November'                       # latest CPI month
CPI_HEADLINE=3.7                       # official CPI 12-month change, latest month
RI_LATEST=4.6                          # Reality Index 12-month change, latest month (1 decimal)
RATE_NOW=[7.18,7.11,7.28,7.21]         # Freddie Mac 30-year weekly rates, latest month
RATE_YAGO=[6.22,6.24,6.26,6.23]        # same month a year earlier
HPI={'US':(702.65,723.22),'FL':(811.07,822.09),'CA':(964.81,970.58),'NY':(1140.29,1202.44),'IL':(541.34,575.01),'TX':(523.60,530.96)}  # FHFA all-transactions, Q3 2025 -> Q3 2026
HOMEINS={'US':4.0,'FL':6.8,'CA':2.3,'NY':8.2,'IL':6.0,'TX':8.7}   # Insurance.com 2026 state table; U.S. = Insurify 2026 projection
PTAX={'US':3.0,'FL':2.7,'CA':2.0,'NY':3.0,'IL':3.0,'TX':3.0}      # FL Save Our Homes cap; CA Prop 13 2%; others ATTOM national average change
# Gasoline: EIA weekly retail regular gasoline (eia.gov/petroleum/gasdiesel), the mid-month week of the CPI month: [price, change from a year ago]. Illinois uses Chicago.
GAS_WEEK='week of Nov 16'
GAS={'US':(3.805,0.743),'FL':(3.525,0.660),'CA':(5.387,0.911),'NY':(4.063,1.005),'IL':(4.193,0.938),'TX':(3.216,0.632)}
# Electricity: EIA Electric Power Monthly Table 5.6.A, residential cents per kWh: (same month a year earlier, latest month)
ELEC_MONTH='October'
ELEC={'US':(17.95,18.64),'FL':(15.72,15.38),'CA':(33.62,32.78),'NY':(27.00,28.59),'IL':(18.70,19.95),'TX':(16.03,16.17)}
CPI={'core':2.9,'furn':1.4,'water':5.6,'phone':1.0,'fhome':3.1,'alc':1.0,'faway':3.9,'newv':0.8,'usedv':-4.9,'vins':-3.3,'vrep':6.5,
     'pub':21.5,'lodg':10.3,'hins':9.0,'med':2.5,'drug':-2.6,'ent':4.3,'pcare':3.9,'edu':3.8,'app':3.8,'misc':4.2}  # BLS CPI Table 2 (vins from BTS when BLS shows a dash; hins = KFF worker family contribution)
# BLS regional CPI-U, 12-month change to the CPI month (Table 1 of each regional release; core from the release text).
# drug = medical care commodities (the U.S. view uses the same series), med = medical care services, edu = tuition, other school fees and childcare,
# ent = recreation, app = apparel, misc = other goods and services, core = all items less food and energy.
REG={
 'NE':{'fhome':2.6,'faway':4.2,'alc':1.8,'newv':1.1,'usedv':-5.6,'med':1.8,'drug':-0.9,'ent':6.7,'edu':3.5,'app':2.0,'misc':4.3,'core':3.8},
 'MW':{'fhome':3.2,'faway':4.7,'alc':1.3,'newv':1.1,'usedv':-5.6,'med':3.7,'drug':-4.3,'ent':4.2,'edu':3.7,'app':2.9,'misc':2.9,'core':3.3},
 'S': {'fhome':2.4,'faway':3.4,'alc':-0.3,'newv':0.6,'usedv':-4.6,'med':2.3,'drug':-2.2,'ent':4.1,'edu':2.6,'app':5.6,'misc':6.1,'core':2.5},
 'W': {'fhome':4.2,'faway':3.5,'alc':1.5,'newv':0.6,'usedv':-4.6,'med':2.3,'drug':-2.9,'ent':2.9,'edu':5.2,'app':3.6,'misc':2.7,'core':2.5},
}
REGION={'US':None,'FL':'S','TX':'S','CA':'W','NY':'NE','IL':'MW'}
REGION_NAME={'NE':'Northeast','MW':'Midwest','S':'South','W':'West'}
# ---------- WEIGHTS: BLS CE highest 20% of income (annual dollars). U.S. 2022; CA, FL, NY, TX 2022-23 two-year averages; IL uses U.S. ----------
K=['mort','ptax','mrio','hhops','hkeep','furn','elec','water','phone','fhome','alc','faway','vpur','gas','ovx','vins','vrep','pub','lodg','hins','med','drug','ent','pcare','edu','app','misc']
CE={
 'US':[7470,5525,5223,3914,1215,5392,2185,1117,2026,8523,1234,7191,9722,4601,6459,2285,1934,2145,3532,5654,2042,786,7389,1544,3678,3611,1878],
 'FL':[6407.97,4179.90,6536.33,3767.13,1046.56,5185.55,2606.13,864.80,1751.95,7618.67,1513.56,5851.35,11324.23,3976.04,6388.86,2945.87,1579.77,2028.93,2929.54,4882.38,1613.04,531.20,6439.95,1453.90,2461.78,2918.66,1307.26],
 'CA':[11877.24,6707.18,4799.12,4984.81,1246.06,5928.78,2297.96,1437.04,2004.62,9331.29,1552.79,9297.53,10167.79,4922.44,6843.07,2664.67,1781.33,2768.11,4029.10,5833.30,1869.77,585.98,6456.63,1682.55,4467.09,4283.44,2313.14],
 'NY':[6699.45,8362.20,4439.63,3987.49,1042.55,3757.13,2368.07,603.62,1905.95,8410.06,1698.30,8987.44,8981.28,2963.85,6414.43,2130.59,1400.87,3710.89,5079.02,4780.05,2304.03,717.86,8880.84,2120.02,6540.73,4722.56,1855.05],
 'TX':[6180.74,5642.99,4501.49,3214.49,1356.67,4260.57,2634.80,1324.15,2027.81,7446.61,995.98,8228.88,12432.40,4208.10,6438.94,2994.03,1615.16,1425.90,2402.94,5859.14,1874.03,698.90,7739.04,1307.99,2266.61,3589.01,2061.72],
}
CE['IL']=CE['US']
# ---------- MODEL ----------
pf=lambda r:(r/1200)/(1-(1+r/1200)**-360)
RATE=pf(sum(RATE_NOW)/len(RATE_NOW))/pf(sum(RATE_YAGO)/len(RATE_YAGO))
NAMES={'US':'U.S.','FL':'Florida','CA':'California','NY':'New York','IL':'Illinois','TX':'Texas'}
ORDER=['US','FL','CA','NY','IL','TX']
GN={'home':'Home buying cost, new purchase','travel':'Flights and vacation lodging','gas':'Gasoline','hlth':'Health insurance premiums','hins':'Home insurance',
 'util':'Utilities and phone','dine':'Dining out','other':'Entertainment, education and other','groc':'Groceries','ptax':'Property tax','upkeep':'Home upkeep and furnishings','med':'Medical care and drugs','veh':'Vehicles, auto insurance and repairs'}
PROSE={'home':'new-home mortgage payments','travel':'travel','gas':'gasoline','hlth':'health insurance premiums','hins':'home insurance','util':'utilities and phone',
 'dine':'dining out','other':'entertainment and education','groc':'groceries','ptax':'property tax','upkeep':'home upkeep','med':'medical care','veh':'vehicles'}
def compute(st):
    d=dict(zip(K,CE[st])); hpi=HPI[st][1]/HPI[st][0]; hb=(hpi*RATE-1)*100; c=dict(CPI)
    if REGION[st]: c.update(REG[REGION[st]])
    VEH=0.6*c['newv']+0.4*c['usedv']
    gas=GAS[st][1]/(GAS[st][0]-GAS[st][1])*100; elec=(ELEC[st][1]/ELEC[st][0]-1)*100
    items=[('home',d['mort'],hb),('ptax',d['ptax'],PTAX[st]),('hins',d['mrio']/2,HOMEINS[st]),('upkeep',d['mrio']/2,c['core']),('upkeep',d['hhops'],c['core']),
      ('upkeep',d['hkeep']+d['furn'],c['furn']),('util',d['elec'],elec),('util',d['water'],c['water']),('util',d['phone'],c['phone']),
      ('groc',d['fhome'],c['fhome']),('groc',d['alc'],c['alc']),('dine',d['faway'],c['faway']),('veh',d['vpur'],VEH),('veh',d['vins'],c['vins']),
      ('veh',d['vrep'],c['vrep']),('veh',d['ovx']-d['vins']-d['vrep'],c['core']),('gas',d['gas'],gas),('travel',d['pub'],c['pub']),('travel',d['lodg'],c['lodg']),
      ('hlth',d['hins'],c['hins']),('med',d['med'],c['med']),('med',d['drug'],c['drug']),('other',d['ent'],c['ent']),('other',d['pcare'],c['pcare']),
      ('other',d['edu'],c['edu']),('other',d['app'],c['app']),('other',d['misc'],c['misc'])]
    T=sum(i[1] for i in items); G={}
    for g,w,r in items: a=G.setdefault(g,[0,0]); a[0]+=w; a[1]+=w*r
    rows=sorted([(g,GN[g]+(', Florida homestead' if (g=='ptax' and st=='FL') else ''),round(x[1]/x[0],1),round(x[0]/T*100)) for g,x in G.items()],key=lambda r:-r[2])
    return {'tot':round(sum(i[1]*i[2] for i in items)/T,1),'stay':round(sum(i[1]*(0 if i[0]=='home' else i[2]) for i in items)/T,1),'T':T,
            'hpi':round((hpi-1)*100,1),'gas':round(gas,1),'elec':round(elec,1),'rows':rows,'vshare':round(G['veh'][0]/T*100),'vchg':G['veh'][1]/G['veh'][0]}
def r100(x): return '{:,}'.format(int(round(x/100.0)*100))
def pct(x): return ('+' if x>=0 else '\u2212')+f'{abs(x)}%'
def view(k):
    s=compute(k); nm=NAMES[k]
    top=[PROSE[r[0]] for r in s['rows'][:4]]
    who='a higher-income U.S. household that owns its home' if k=='US' else f'a higher-income household in {nm} that owns its home'
    m=[f"We estimate that living costs for {who} rose {s['tot']}% over the past year.",
       f"For a household with a fixed-rate mortgage that is not moving, the increase was {s['stay']}%.",
       f"{top[0][0].upper()+top[0][1:]}, {top[1]}, {top[2]} and {top[3]} rose fastest."]
    if s['vchg']<0: m.append(f"Vehicles, {s['vshare']}% of spending, cost less, because used cars and auto insurance got cheaper.")
    if k=='US': m.append("Each item's share of spending, shown in parentheses, comes from U.S. households in the top fifth of income in 2022.")
    else:
        rg=REGION_NAME[REGION[k]]
        if k=='IL': m+=["Electricity, home prices and home insurance are Illinois figures, and gasoline uses Chicago prices.",
                        f"Most other prices are BLS figures for the {rg} region. Shares of spending are national, because the BLS does not publish Illinois spending by income."]
        else:
            own='gasoline, electricity, home prices, home insurance and property tax' if k in ('FL','CA') else 'gasoline, electricity, home prices and home insurance'
            m+=[f"Shares of spending, {own} are {nm} figures.",f"Most other prices are BLS figures for the {rg} region."]
    T=s['T']; ins=pct(HOMEINS[k])+(' (projection)' if k=='US' else '')
    return {"display":pct(s['tot']),"unitNote":f"{nm} · past 12 months, mostly to {MONTH} · {s['stay']}% with a fixed-rate mortgage",
      "items":[[f"{n} ({w}%)",v] for g,n,v,w in s['rows']],
      "facts":[["Owner household, with the cost of buying a home",pct(s['tot'])],["Owner household, fixed-rate mortgage, not moving",pct(s['stay'])]],
      "moreFacts":[[f"Gasoline, {'Chicago' if k=='IL' else nm}, {GAS_WEEK}",pct(s['gas'])],[f"Electricity, {nm}, {ELEC_MONTH}",pct(s['elec'])],
                   [f"Home prices, {nm}, year to third quarter",pct(s['hpi'])],[f"Home insurance, {nm}, 2026",ins],[f"Official CPI, {MONTH}",pct(CPI_HEADLINE)],[f"Reality Index, {MONTH}",pct(RI_LATEST)]],
      "meaning":" ".join(m),
      "owner":(f"Owners setting their own pay or distributions can use {s['stay']}% to {s['tot']}% as their household cost increase. "
               f"On ${r100(T)} of household spending, that is ${r100(T*s['stay']/100)} to ${r100(T*s['tot']/100)} a year.")}
if __name__=='__main__':
    SRC,OUT=sys.argv[1],sys.argv[2]
    h=open(SRC,encoding='utf-8').read()
    pat=re.compile(r'(<script id="dashboard-data" type="application/json">)(.*?)(</script>)',re.S)
    d=json.loads(pat.search(h).group(2))
    eco=[x for x in d['sections'] if x['id']=='economy'][0]
    grp=[g for g in eco['groups'] if g['title']=='Consumer prices'][0]
    card=[m for m in grp['metrics'] if m['title']=='Owner Household Cost Index (Emerge)'][0]
    card['variants']['data']={k:view(k) for k in ORDER}
    card['refLine']={"at":CPI_HEADLINE,"label":f"Official CPI {CPI_HEADLINE}%"}
    [c for c in eco['keys'] if c['target']==card['title']][0]['text']=f"Owner costs {card['variants']['data']['US']['display']}"
    blob=json.dumps(d,indent=1,ensure_ascii=False).replace('</','<\\/')
    h=pat.sub(lambda x: x.group(1)+blob+x.group(3),h,count=1)
    open(OUT,'w',encoding='utf-8').write(h)
    for k in ORDER: v=card['variants']['data'][k]; print(k,v['display'],v['facts'][1][1])
