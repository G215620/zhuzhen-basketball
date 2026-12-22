"""Audit basketball test annotations without extracting sensor or video files."""
import csv
import io
import json
import zipfile
from collections import defaultdict
from pathlib import Path


def summarize(rows):
    periods=defaultdict(dict)
    for row in rows:
        period=periods[int(row['period'])]
        i=int(row['fragment_number'])
        if i in period:
            raise ValueError('重复片段')
        period[i]=row['camera_selected']
    adjacent=same=0
    for period in periods.values():
        for i,cam in period.items():
            if i-1 in period:
                adjacent+=1
                same+=int(cam==period[i-1])
    return dict(periods=len(periods),fragments=sum(map(len,periods.values())),
                adjacent=adjacent,unchanged=same,changes=adjacent-same)


def audit(path):
    events={}
    with zipfile.ZipFile(path) as archive:
        for name in sorted(archive.namelist()):
            if not name.startswith('data/fragments/test/') or not name.endswith('_FRAGMENTS.csv'):
                continue
            with io.TextIOWrapper(archive.open(name),encoding='utf-8-sig') as stream:
                if next(csv.DictReader(stream))['sport_genre']!='basketball':
                    continue
            event=Path(name).name.removesuffix('_FRAGMENTS.csv')
            labels=f'data/annotations/{event}_ANNOTATIONS.csv'
            with io.TextIOWrapper(archive.open(labels),encoding='utf-8-sig') as stream:
                events[event]=summarize(csv.DictReader(stream))
    if not events:
        raise ValueError('没有篮球测试集标注')
    return dict(events=events,total={k:sum(e[k] for e in events.values())
                                   for k in next(iter(events.values()))})


if __name__=='__main__':
    folder=Path(__file__).parent/'evaluation'
    report=audit(folder/'tmp/muvs.zip')
    (folder/'muvs.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(report['total'])
