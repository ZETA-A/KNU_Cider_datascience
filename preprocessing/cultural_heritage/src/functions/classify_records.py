import pandas as pd

from functions.date_bounds import date_bounds

GROUPS = {
    '11': 'national_designated', '12': 'national_designated', '13': 'national_designated', '18': 'national_designated',
    '21': 'provincial_designated', '23': 'provincial_designated', '24': 'provincial_designated', '31': 'provincial_designated',
    '79': 'national_registered', '25': 'provincial_registered',
    '15': 'natural', '16': 'natural', '55': 'natural', '66': 'natural',
    '17': 'intangible', '22': 'intangible', '80': 'intangible', '14': 'legacy_mixed',
}
CULTURAL_GROUPS = ['national_designated', 'provincial_designated', 'national_registered', 'provincial_registered']


def classify_records(records):
    result = records.copy()
    if result.ccbaCpno.eq('').any() or result.ccbaCpno.duplicated().any():
        raise ValueError('국가유산연계번호 누락·중복')
    result['heritage_id'] = result.ccbaCpno
    result['group'] = result.ccbaKdcd.map(GROUPS).fillna('unclassified')
    natural = result.gcodeName.str.contains('자연유산', regex=False)
    result.loc[natural & ~result.group.eq('intangible'), 'group'] = 'natural'
    result.loc[result.ccbaKdcd.eq('23') & result.gcodeName.eq(''), 'group'] = 'unclassified_monument'
    result['in_scope'] = result.group.isin(CULTURAL_GROUPS)
    for raw, prefix in [('ccbaAsdt', 'designation'), ('ccbaCndt', 'cancellation')]:
        bounds = pd.DataFrame(result[raw].map(date_bounds).tolist(), columns=[prefix + '_min', prefix + '_max', prefix + '_precision'], index=result.index)
        result = pd.concat([result, bounds], axis=1)
    result['date_status'] = 'ok'
    result.loc[result.designation_precision.isin(['year', 'month']) | result.cancellation_precision.isin(['year', 'month']), 'date_status'] = 'partial_date'
    result.loc[result.designation_min.isna(), 'date_status'] = 'unknown_designation_date'
    result.loc[result.ccbaCncl.eq('Y') & result.cancellation_min.isna(), 'date_status'] = 'unknown_cancellation_date'
    result.loc[~result.ccbaCncl.isin(['Y', 'N']), 'date_status'] = 'unknown_cancellation_state'
    inconsistent = (result.ccbaCncl.eq('N') & result.ccbaCndt.ne('')) | (result.cancellation_max < result.designation_min)
    result.loc[inconsistent, 'date_status'] = 'inconsistent_dates'
    classification = result[['ccbaKdcd', 'ccmaName', 'gcodeName', 'group', 'in_scope']].drop_duplicates().sort_values(['ccbaKdcd', 'gcodeName'])
    return result, classification
