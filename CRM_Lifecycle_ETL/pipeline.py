
import pandas as pd
import sqlite3
import re
import logging
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TODAY = pd.Timestamp('2026-11-16')

TEAMS = [
    'Inside Sales',
    'Enterprise Sales',
    'Customer Success (Onboarding)',
    'Service',
    'Renewals',
    'Win-back',
    'Account Management',
    'Marketing Nurture',
    'Reactivation'
]

WEIGHTS = {
    'web_visit': 2,
    'email_open': 3,
    'form_submit': 10,
    'call': 15,
    'meeting': 20,
    'demo_request': 30
}

COUNTRIES = {
    'india': 'India',
    'in': 'India',
    'usa': 'United States',
    'us': 'United States',
    'united states': 'United States',
    'uk': 'United Kingdom',
    'united kingdom': 'United Kingdom',
    'germany': 'Germany',
    'uae': 'United Arab Emirates'
}


def clean_email(value):
    value = value.strip().lower()

    if re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value):
        return value

    return ''


def clean_phone(value):
    digits = re.sub(r'\D', '', value)

    if 10 <= len(digits) <= 15:
        return digits

    return ''


def clean_date(value):
    for fmt in ['%Y-%m-%d', '%d/%m/%Y', '%d-%b-%Y']:
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass

    return ''


def clean_amount(value):
    try:
        amount = float(value.replace('$', '').replace(',', '').strip())

        if 0 <= amount < float('inf'):
            return amount

        return None

    except ValueError:
        return None


# Lifecycle classification and team routing
def route(customer, urgent, support, expiry, first_order,
          open_opp, lost, inactive, score, status, size):

    sales = 'Enterprise Sales' if size >= 200 else 'Inside Sales'

    if customer:

        if urgent:
            return (
                'Customer - Service', 'Service', 'P1',
                'High severity or escalated unresolved ticket'
            )

        if expiry < 0:
            return (
                'Customer - Lapsed', 'Win-back', 'P1',
                'Latest contract expired'
            )

        if expiry <= 60:
            return (
                'Customer - Renewal', 'Renewals', 'P1',
                'Contract ends within 60 days'
            )

        if support:
            return (
                'Customer - Service', 'Service', 'P2',
                'Unresolved support ticket'
            )

        if first_order <= 30:
            return (
                'Customer - Onboarding',
                'Customer Success (Onboarding)', 'P2',
                'First purchase within 30 days'
            )

        return (
            'Customer - Active', 'Account Management',
            'P3', 'Active customer'
        )

    if open_opp:
        return 'Opportunity', sales, 'P1', 'Open sales opportunity'

    if lost:
        return (
            'Lost', 'Win-back', 'P3',
            'Lost or disqualified without open opportunity'
        )

    if inactive:
        return (
            'Dormant', 'Reactivation', 'P3',
            'No activity for more than 90 days'
        )

    if score >= 60 or status == 'Qualified':
        return (
            'SQL', sales, 'P1',
            'Score at least 60 or CRM qualified'
        )

    if score >= 25:
        return (
            'MQL', 'Marketing Nurture', 'P2',
            'Score at least 25'
        )

    return (
        'Subscriber', 'Marketing Nurture',
        'P3', 'Low engagement'
    )


def run():

    out = ROOT / 'outputs'
    out.mkdir(exist_ok=True)

    logging.basicConfig(
        filename=out / 'pipeline.log',
        filemode='w',
        level=logging.INFO,
        format='%(levelname)s %(message)s',
        force=True
    )

    rejects = []

    # Store rejected records
    def reject(table, row, reason, action='quarantined'):

        rejects.append({
            'table': table,
            'source_row': row.name + 2,
            'record_id': row.iloc[0],
            'reason': reason,
            'action': action,
            'raw_record': row.to_json()
        })

    # Read CSV files
    def read(name):

        df = pd.read_csv(
            ROOT / 'data/raw' / f'{name}.csv',
            dtype=str,
            keep_default_na=False
        )

        logging.info('%s extracted: %s', name, len(df))

        return df.apply(lambda col: col.str.strip())

    # Extract leads
    raw = read('leads')

    leads = []
    mapping = {}
    emails = {}

    # Clean and deduplicate leads
    for i, row in raw.iterrows():

        r = row.to_dict()

        r['email'] = clean_email(r['email'])
        r['phone'] = clean_phone(r['phone'])
        r['created_date'] = clean_date(r['created_date'])

        r['country'] = COUNTRIES.get(
            r['country'].lower(), 'Unknown'
        )

        r['lead_status'] = r['lead_status'].title()

        valid_status = [
            'New', 'Working', 'Qualified',
            'Converted', 'Lost', 'Disqualified'
        ]

        if (
            not r['lead_id']
            or not r['created_date']
            or r['created_date'] > str(TODAY.date())
            or not (r['email'] or r['phone'])
            or r['lead_status'] not in valid_status
        ):

            reject(
                'leads', row,
                'Missing ID/contact, invalid creation date or status'
            )

            continue

        if r['lead_id'] in mapping:

            reject('leads', row, 'Repeated lead ID')
            continue

        if r['email'] and r['email'] in emails:

            mapping[r['lead_id']] = emails[r['email']]

            reject(
                'leads',
                row,
                'Duplicate email; children remapped to '
                + mapping[r['lead_id']],
                'merged'
            )

            continue

        mapping[r['lead_id']] = r['lead_id']

        if r['email']:
            emails[r['email']] = r['lead_id']

        if (
            not r['email']
            or not r['phone']
            or r['country'] == 'Unknown'
        ):

            reject(
                'leads',
                row,
                'Invalid/missing contact field or country normalized',
                'retained'
            )

        try:
            r['company_size'] = max(0, int(r['company_size']))

        except ValueError:
            r['company_size'] = 0

        leads.append(r)

    tables = {
        'leads': pd.DataFrame(leads, columns=raw.columns)
    }

    # Validation rules for remaining CSV files
    for name, dates, allowed in [

        (
            'activities',
            ['activity_date'],
            {'activity_type': list(WEIGHTS)}
        ),

        (
            'opportunities',
            ['close_date'],
            {
                'stage': [
                    'Qualification',
                    'Proposal',
                    'Negotiation',
                    'Closed Won',
                    'Closed Lost'
                ]
            }
        ),

        (
            'orders',
            ['order_date', 'contract_end_date'],
            {}
        ),

        (
            'tickets',
            ['opened_date'],
            {
                'status': [
                    'Open', 'Pending', 'Escalated', 'Closed'
                ],
                'severity': ['Low', 'Medium', 'High']
            }
        )
    ]:

        df = read(name)

        rows = []
        seen = set()

        for i, row in df.iterrows():

            r = row.to_dict()
            key = row.iloc[0]
            reason = ''

            if not key or key in seen:

                reason = 'Missing or duplicate record ID'

            elif r['lead_id'] not in mapping:

                reason = 'Unmatched or rejected lead'

            else:

                # Link child records to the correct lead
                r['lead_id'] = mapping[r['lead_id']]

                # Validate dates
                for col in dates:

                    r[col] = clean_date(r[col])

                    if not r[col]:

                        reason = 'Invalid date: ' + col

                    elif (
                        col in [
                            'activity_date',
                            'order_date',
                            'opened_date'
                        ]
                        and r[col] > str(TODAY.date())
                    ):

                        reason = 'Future event: ' + col

                # Validate status and activity type
                for col, values in allowed.items():

                    if col == 'activity_type':
                        r[col] = r[col].lower()
                    else:
                        r[col] = r[col].title()

                    if r[col] not in values:
                        reason = 'Invalid ' + col

                # Validate amounts
                if 'amount' in r:

                    r['amount'] = clean_amount(r['amount'])

                    if r['amount'] is None:
                        reason = 'Invalid amount'

                # Validate contract dates
                if (
                    name == 'orders'
                    and r['contract_end_date'] < r['order_date']
                ):

                    reason = 'Contract ends before order'

                # Validate closed opportunities
                if (
                    name == 'opportunities'
                    and r['stage'] in ['Closed Won', 'Closed Lost']
                    and r['close_date'] > str(TODAY.date())
                ):

                    reason = 'Future closed opportunity'

            if reason:

                reject(name, row, reason)
                continue

            seen.add(key)
            rows.append(r)

        tables[name] = pd.DataFrame(
            rows, columns=df.columns
        )

    # Lead scoring and lifecycle classification
    results = []

    for r in leads:

        lid = r['lead_id']

        a = tables['activities']
        a = a[a.lead_id == lid]

        o = tables['orders']
        o = o[o.lead_id == lid]

        p = tables['opportunities']
        p = p[p.lead_id == lid]

        t = tables['tickets']
        t = t[
            (t.lead_id == lid) &
            (t.status != 'Closed')
        ]

        # Activities from the last 90 days
        recent = a[
            a.activity_date >=
            str((TODAY - pd.Timedelta(days=90)).date())
        ]

        # Calculate lead score
        score = min(
            100,
            sum(WEIGHTS[x] for x in recent.activity_type)
        )

        last = max(
            [r['created_date']] + list(a.activity_date)
        )

        customer = not o.empty

        if customer:

            expiry = (
                pd.Timestamp(o.contract_end_date.max()) - TODAY
            ).days

            first = (
                TODAY - pd.Timestamp(o.order_date.min())
            ).days

        else:

            expiry = 9999
            first = 9999

        urgent = bool(
            (
                (t.severity == 'High') |
                (t.status == 'Escalated')
            ).any()
        )

        support = not t.empty

        open_opp = bool(
            p.stage.isin([
                'Qualification',
                'Proposal',
                'Negotiation'
            ]).any()
        )

        lost = (
            r['lead_status'] in ['Lost', 'Disqualified']
            or bool((p.stage == 'Closed Lost').any())
        )

        inactive = (
            TODAY - pd.Timestamp(last)
        ).days > 90

        stage, team, priority, reason = route(
            customer,
            urgent,
            support,
            expiry,
            first,
            open_opp,
            lost,
            inactive,
            score,
            r['lead_status'],
            r['company_size']
        )

        results.append({

            'lead_id': lid,
            'email': r['email'],
            'phone': r['phone'],
            'source': r['source'],
            'score': score,
            'lifecycle_stage': stage,
            'team': team,
            'priority': priority,
            'reason': reason,
            'lifetime_value': float(o.amount.sum()),
            'as_of_date': str(TODAY.date())

        })

    # Create routing table
    tables['routing'] = pd.DataFrame(results)

    # Create lead mapping table
    tables['lead_mapping'] = pd.DataFrame(
        list(mapping.items()),
        columns=[
            'source_lead_id',
            'canonical_lead_id'
        ]
    )

    # Create rejects table
    tables['rejects'] = pd.DataFrame(
        rejects,
        columns=[
            'table',
            'source_row',
            'record_id',
            'reason',
            'action',
            'raw_record'
        ]
    )

    # Create temporary database
    temp = out / 'crm.tmp.db'

    if temp.exists():
        temp.unlink()

    # Load cleaned data into SQLite
    conn = sqlite3.connect(temp)

    try:

        with conn:

            for name, df in tables.items():

                df.to_sql(
                    name,
                    conn,
                    index=False,
                    if_exists='replace'
                )

                logging.info(
                    '%s loaded: %s', name, len(df)
                )

            # Create unique indexes
            for name, key in [

                ('leads', 'lead_id'),
                ('activities', 'activity_id'),
                ('opportunities', 'opp_id'),
                ('orders', 'order_id'),
                ('tickets', 'ticket_id'),
                ('routing', 'lead_id'),
                ('lead_mapping', 'source_lead_id')

            ]:

                conn.execute(
                    f'CREATE UNIQUE INDEX idx_{name} '
                    f'ON {name} ({key})'
                )

            # Validate routing records
            assert len(tables['routing']) == len(tables['leads'])

            # Validate relationships
            for name in [
                'activities',
                'opportunities',
                'orders',
                'tickets'
            ]:

                assert set(tables[name].lead_id) <= set(
                    tables['leads'].lead_id
                )

    finally:

        # Close database connection to avoid Windows file-lock error
        conn.close()

    # Replace the previous database
    temp.replace(out / 'crm.db')

    # Generate separate work queues for each team
    for team in TEAMS:

        queue = tables['routing'][
            tables['routing'].team == team
        ].sort_values(
            ['priority', 'score', 'lead_id'],
            ascending=[True, False, True]
        )

        filename = re.sub(
            r'[^a-z]+',
            '_',
            team.lower()
        ).strip('_') + '.csv'

        queue.to_csv(
            out / filename,
            index=False
        )

        logging.info(
            '%s queue: %s', team, len(queue)
        )

    # Save rejected records
    tables['rejects'].to_csv(
        out / 'rejects.csv',
        index=False
    )

    logging.info(
        'Reject audit actions: %s',
        tables['rejects'].action.value_counts().to_dict()
    )

    print(
        'Pipeline completed:',
        len(leads),
        'clean leads. See outputs/.'
    )


if __name__ == '__main__':
    run()
