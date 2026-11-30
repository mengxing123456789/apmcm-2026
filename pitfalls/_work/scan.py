# -*- coding: utf-8 -*-
import os,re,json,glob
D=r"<workspace>\APMCM2025_C\refs\award_text"
files=[f for f in sorted(os.listdir(D)) if f.endswith('.txt') and '年' in f]
KEYS=['assumption','hypothes','notation','symbol','analysis of','problem analysis','restatement','summary','sensitivity','evaluation','strength','weakness','advantage','disadvantage','conclusion','references','appendix','data collection','data preprocessing','model testing','error analysis','stability','robustness','further discussion','extension','future work','introduction','model building','model establishment','solution','test analysis','short summary','innovation','abstract','keywords']
for f in files:
    s=open(os.path.join(D,f),encoding='utf-8',errors='ignore').read()
    lines=s.split('\n')
    # find TOC region: lines containing many dots
    toc=[l.strip() for l in lines if re.search(r'\.\s?\.\s?\.',l)]
    print('='*6,f,len(lines))
    for l in toc[:60]:
        l=re.sub(r'[\.\s]{4,}',' ... ',l)
        print('  ',l[:120])
