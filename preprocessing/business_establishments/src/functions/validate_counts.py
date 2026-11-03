import pandas as pd


def validate_counts(values, total, label):
    if pd.isna(total):
        return
    known = [value for value in values if pd.notna(value)]
    subtotal = sum(known)
    if subtotal > total or (len(known) == len(values) and subtotal != total):
        raise ValueError(f'{label}: 합계 불일치')
