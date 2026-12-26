"""Consensus history for US releases (ForexFactory, Jan 2007 to Mar 2023) and the extra FRED inputs.

python3 -I build.py <work dir>
  - downloads github.com/epsoft/dataset-forexfactory (GPL-3) as a zip into <work dir> (untrusted: only read as CSV);
  - keeps the USD releases listed in TITLES, parses values ('0.20%', '167K', '1.2M'), the release time (ET) and the
    reference period, and writes research-hist/ff_consensus.parquet (not in the repo);
  - fetches TOTALSA (light vehicle sales) from FRED with curl into research-hist/fred_totalsa.parquet.
"""
import io, os, subprocess, sys, zipfile
import pandas as pd

OUT = '/mnt/project-files/research-hist/'
URL = 'https://codeload.github.com/epsoft/dataset-forexfactory/zip/refs/heads/main'
TITLES = {'CPI m/m': 'cpi', 'Core CPI m/m': 'corecpi', 'Core PCE Price Index m/m': 'corepce', 'Non-Farm Employment Change': 'nfp',
          'Unemployment Rate': 'ur', 'Unemployment Claims': 'claims', 'Retail Sales m/m': 'retail', 'Core Retail Sales m/m': 'coreretail',
          'ADP Non-Farm Employment Change': 'adp', 'PPI m/m': 'ppi', 'Core PPI m/m': 'coreppi', 'Average Hourly Earnings m/m': 'ahe'}


def num(s):
    if not isinstance(s, str) or not s.strip():
        return None
    s = s.strip().replace(',', '')
    mult = {'K': 1, 'M': 1e3, 'B': 1e6, '%': 1}.get(s[-1], None)   # payrolls and claims in thousands
    try:
        return float(s[:-1]) * mult if mult else float(s)
    except ValueError:
        return None


def ref_period(key, ts):
    m = ts.to_period('M')
    if key == 'claims':                                   # week ending the Saturday before the Thursday release
        return (ts.normalize() - pd.Timedelta(days=(ts.weekday() - 5) % 7)).strftime('%Y-%m-%d')
    if key == 'adp' and ts.day >= 25:                     # ADP comes out the Wednesday before payrolls, sometimes still in month X
        return str(m)
    if key == 'corepce':                                  # PCE for month X comes out at the end of X+1 or the first days of X+2
        return str(m - 1 if ts.day >= 20 else m - 2)
    if key in ('cpi', 'corecpi', 'ppi', 'coreppi', 'retail', 'coreretail') and ts.day <= 7:
        return str(m - 2)                                 # releases delayed by a government shutdown (e.g. Feb 2019 retail sales on 1 Apr)
    return str(m - 1)


def main(work):
    os.makedirs(work, exist_ok=True)
    zp = os.path.join(work, 'ffds.zip')
    subprocess.run(['curl', '-s', '-L', '-m', '180', '-o', zp, URL], check=True)
    z = zipfile.ZipFile(zp)
    d = pd.read_csv(io.BytesIO(z.read('dataset-forexfactory-main/events.csv')), dtype=str)
    d = d[(d.Currency == 'USD') & d.title.isin(TITLES)].copy()
    d['key'] = d.title.map(TITLES)
    d['ts'] = pd.to_datetime(d.timeofevent, format='%y/%m/%d %H:%M')
    for a, b in [('actual', 'actual'), ('forcast', 'cons'), ('previous', 'prev')]:
        d[b] = d[a].map(num)
    d['ref'] = [ref_period(k, t) for k, t in zip(d.key, d.ts)]
    # the Dec 2018-Jan 2019 shutdown shifted retail sales and PCE out of their usual slots: their reference months are
    # ambiguous in this file, so those releases are left out
    amb = d.key.isin(['retail', 'coreretail', 'corepce']) & (d.ts > '2019-01-15') & (d.ts < '2019-04-15')
    print('left out (2019 shutdown):', int(amb.sum()))
    d = d[~amb]
    d = d[['key', 'ts', 'ref', 'actual', 'cons', 'prev']].dropna(subset=['actual', 'cons']).sort_values(['key', 'ts'])
    dup = d.duplicated(['key', 'ref'], keep='last')
    print('dropped duplicate reference periods:', int(dup.sum()))
    d = d[~dup].reset_index(drop=True)
    d.to_parquet(OUT + 'ff_consensus.parquet', index=False)
    print(d.groupby('key').agg(n=('ref', 'size'), first=('ref', 'min'), last=('ref', 'max')).to_string())
    csv = subprocess.run(['curl', '-s', '-m', '60', 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=TOTALSA'],
                         check=True, capture_output=True, text=True).stdout
    t = pd.read_csv(io.StringIO(csv))
    t.columns = ['ts', 'v']
    t['ts'] = pd.to_datetime(t.ts)
    t['v'] = pd.to_numeric(t.v, errors='coerce')
    t.dropna().to_parquet(OUT + 'fred_totalsa.parquet', index=False)
    print('TOTALSA', len(t), t.ts.min().date(), t.ts.max().date())




def confirm(csv_path):
    """Confirmation sample (never used to design or tune): releases from Apr 2023 in the second public FF file
    (huggingface.co/datasets/obrotowy/Forex_Factory_Calendar, to Apr 2025; times in Tehran time, converted to New York).
    Written to research-hist/ff_consensus_2325.parquet, apart from the development file."""
    d = pd.read_csv(csv_path, dtype=str, usecols=['DateTime', 'Currency', 'Event', 'Actual', 'Forecast', 'Previous'])
    d = d[(d.Currency == 'USD') & d.Event.isin(TITLES)].copy()
    d['key'] = d.Event.map(TITLES)
    d['ts'] = pd.to_datetime(d.DateTime, utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None)
    d = d[d.ts >= '2023-04-01']
    for a, b in [('Actual', 'actual'), ('Forecast', 'cons'), ('Previous', 'prev')]:
        d[b] = d[a].map(num)
    d['ref'] = [ref_period(k, t) for k, t in zip(d.key, d.ts)]
    d = d[['key', 'ts', 'ref', 'actual', 'cons', 'prev']].dropna(subset=['actual', 'cons']).sort_values(['key', 'ts'])
    d = d[~d.duplicated(['key', 'ref'], keep='last')].reset_index(drop=True)
    d.to_parquet(OUT + 'ff_consensus_2325.parquet', index=False)
    print(d.groupby('key').agg(n=('ref', 'size'), first=('ref', 'min'), last=('ref', 'max')).to_string())


if __name__ == '__main__':
    if sys.argv[1] == 'confirm':
        confirm(sys.argv[2])
    else:
        main(sys.argv[1])
