import pandas as pd
import numpy as np
from collections import defaultdict

def detect_fraud(df, dataset_label=""):
    df = df.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['hour'] = df['timestamp'].dt.hour
    df['fraud_flag'] = 0
    df['fraud_type'] = 'NORMAL'

    df_sorted = df.sort_values('timestamp').copy()

    device_fraud_indices = set()
    for dev_id, grp in df_sorted.groupby('device_id'):
        if grp['sender_acc'].nunique() < 8:
            continue
        grp = grp.sort_values('timestamp').reset_index()
        times = grp['timestamp'].values
        for i in range(len(grp)):
            window_end = times[i] + np.timedelta64(45, 'm')
            mask = (times >= times[i]) & (times <= window_end)
            if grp.loc[mask, 'sender_acc'].nunique() >= 8:
                device_fraud_indices.update(grp.loc[mask, 'index'].tolist())
                break
    if device_fraud_indices:
        df.loc[list(device_fraud_indices), 'fraud_flag'] = 1
        df.loc[list(device_fraud_indices), 'fraud_type'] = 'DEVICE_SHARING_FRAUD'

    
    UNFAMILIAR_CITIES = {'Lucknow', 'Surat', 'Jaipur'}
    mask_ato = (
        df['device_id'].str.match(r'DEV9\d+', na=False) &
        df['city'].isin(UNFAMILIAR_CITIES) &
        df['hour'].between(2, 5) &
        (df['merchant_category'] == 'ATM_Withdrawal') &
        (df['login_method'] == 'NetBanking') &
        (df['fraud_flag'] == 0)
    )
    df.loc[mask_ato, 'fraud_flag'] = 1
    df.loc[mask_ato, 'fraud_type'] = 'ACCOUNT_TAKEOVER'

    mask_pension = (
        df['device_id'].str.match(r'DEV9\d+', na=False) &
        (df['account_age_days'] >= 2000) &
        (~df['city'].isin(UNFAMILIAR_CITIES)) &
        ((df['hour'] <= 6) | (df['hour'] >= 22)) &
        (df['merchant_category'] == 'ATM_Withdrawal') &
        (df['login_method'] == 'NetBanking') &
        (df['fraud_flag'] == 0)
    )
    df.loc[mask_pension, 'fraud_flag'] = 1
    df.loc[mask_pension, 'fraud_type'] = 'PENSION_FRAUD'

    
    mask_lnhv = (
        (df['merchant_category'] == 'ATM_Withdrawal') &
        df['hour'].between(1, 4) &
        (df['amount'] > 50000) &
        (df['login_method'] == 'NetBanking') &
        (~df['device_id'].str.match(r'DEV9\d+', na=False)) &
        (df['account_age_days'] >= 25) &
        (df['fraud_flag'] == 0)
    )
    df.loc[mask_lnhv, 'fraud_flag'] = 1
    df.loc[mask_lnhv, 'fraud_type'] = 'LATE_NIGHT_HIGH_VALUE'

  
    mask_nahv = (
        (df['account_age_days'] < 25) &
        (df['amount'] > 50000) &
        (df['fraud_flag'] == 0)
    )
    df.loc[mask_nahv, 'fraud_flag'] = 1
    df.loc[mask_nahv, 'fraud_type'] = 'NEW_ACCOUNT_HIGH_VALUE'


    insider_base = df[
        (df['merchant_category'] == 'Branch_Transfer') &
        (df['login_method'] == 'Branch')
    ]
    for sender, grp in insider_base.groupby('sender_acc'):
        if grp['receiver_acc'].nunique() >= 3:
            df.loc[grp.index, 'fraud_flag'] = 1
            df.loc[grp.index, 'fraud_type'] = 'INSIDER_FRAUD'


    velocity_indices = set()
    for (sender, merchant), grp in df_sorted.groupby(['sender_acc', 'merchant_category']):
        if len(grp) < 6:
            continue
        grp = grp.sort_values('timestamp').reset_index()
        times = grp['timestamp'].values
        for i in range(len(grp)):
            window_end = times[i] + np.timedelta64(45, 'm')
            mask = (times >= times[i]) & (times <= window_end)
            if mask.sum() >= 6:
                velocity_indices.update(grp.loc[mask, 'index'].tolist())
                break
    for idx in velocity_indices:
        if df.loc[idx, 'fraud_flag'] == 0:
            df.loc[idx, 'fraud_flag'] = 1
            df.loc[idx, 'fraud_type'] = 'VELOCITY_FRAUD'


    osnb = df[
        (df['merchant_category'] == 'Online_Shopping') &
        (df['login_method'] == 'NetBanking')
    ].sort_values('timestamp').copy()

    if len(osnb) > 0:

        struct_mask = (
            osnb['amount'].between(9700, 9999) |
            osnb['amount'].between(49700, 49999) |
            osnb['amount'].between(97000, 99999)
        )
        structuring_idx = osnb.index[struct_mask].tolist()
        df.loc[structuring_idx, 'fraud_flag'] = 1
        df.loc[structuring_idx, 'fraud_type'] = 'STRUCTURING'

        smurfing_indices = set()
        for sender, grp in osnb.groupby('sender_acc'):
            if grp['receiver_acc'].nunique() < 4 or len(grp) < 4:
                continue
            grp = grp.sort_values('timestamp').reset_index()
            times = grp['timestamp'].values
            for i in range(len(grp)):
                window_end = times[i] + np.timedelta64(30, 'm')
                mask = (times >= times[i]) & (times <= window_end)
                uniq_r = grp.loc[mask, 'receiver_acc'].nunique()
                if uniq_r >= 4 and mask.sum() >= 4:
                    smurfing_indices.update(grp.loc[mask, 'index'].tolist())
                    break
        for idx in smurfing_indices:
            if df.loc[idx, 'fraud_flag'] == 0:
                df.loc[idx, 'fraud_flag'] = 1
                df.loc[idx, 'fraud_type'] = 'SMURFING'

   
        split_indices = set()
        for (sender, receiver), grp in osnb.groupby(['sender_acc', 'receiver_acc']):
            if len(grp) < 3:
                continue
            grp = grp.sort_values('timestamp').reset_index()
            times = grp['timestamp'].values
            span_mins = (times[-1] - times[0]) / np.timedelta64(1, 'm')
            if span_mins <= 120:
                split_indices.update(grp['index'].tolist())
        for idx in split_indices:
            if df.loc[idx, 'fraud_flag'] == 0:
                df.loc[idx, 'fraud_flag'] = 1
                df.loc[idx, 'fraud_type'] = 'SPLIT_TRANSACTION'

       
        sender_to_receivers = defaultdict(set)
        for _, row in osnb.iterrows():
            sender_to_receivers[row['sender_acc']].add(row['receiver_acc'])

        cycle_accounts = set()
        for a in list(sender_to_receivers.keys()):
            for b in sender_to_receivers.get(a, set()):
                for c in sender_to_receivers.get(b, set()):
                    if a in sender_to_receivers.get(c, set()):
                        cycle_accounts.update([a, b, c])

        txn_map = defaultdict(list)
        for idx, row in osnb.iterrows():
            txn_map[(row['sender_acc'], row['receiver_acc'])].append(idx)

        for (s, r), indices in txn_map.items():
            if s in cycle_accounts and r in cycle_accounts:
                for idx in indices:
                    if df.loc[idx, 'fraud_flag'] == 0:
                        df.loc[idx, 'fraud_flag'] = 1
                        df.loc[idx, 'fraud_type'] = 'ROUND_TRIP_LAUNDERING'

      
        sender_counts_osnb = osnb['sender_acc'].value_counts()
        single_once = set(sender_counts_osnb[sender_counts_osnb == 1].index)
        for idx, row in osnb.iterrows():
            if (row['sender_acc'] in single_once and
                    row['amount'] > 40000 and
                    df.loc[idx, 'fraud_flag'] == 0):
                df.loc[idx, 'fraud_flag'] = 1
                df.loc[idx, 'fraud_type'] = 'DORMANT_REACTIVATION'

 
    if 'Wire_Transfer' in df['merchant_category'].values:
        all_senders = set(df['sender_acc'])
        bec_mask = (
            (df['merchant_category'] == 'Wire_Transfer') &
            (~df['receiver_acc'].isin(all_senders)) &
            (df['amount'] > 100000) &
            (df['login_method'] == 'NetBanking') &
            (df['fraud_flag'] == 0)
        )
        df.loc[bec_mask, 'fraud_flag'] = 1
        df.loc[bec_mask, 'fraud_type'] = 'BEC_WIRE_FRAUD'

 
    if 'Forex' in df['merchant_category'].values:
        large_forex = df[
            (df['merchant_category'] == 'Forex') &
            (df['amount'] > 90000) &
            (df['login_method'] == 'NetBanking')
        ]
        repeat_forex_senders = set(
            large_forex['sender_acc'].value_counts()[
                large_forex['sender_acc'].value_counts() >= 2
            ].index
        )
        forex_repeat_mask = (
            (df['merchant_category'] == 'Forex') &
            (df['amount'] > 90000) &
            (df['login_method'] == 'NetBanking') &
            df['sender_acc'].isin(repeat_forex_senders) &
            (df['fraud_flag'] == 0)
        )
        df.loc[forex_repeat_mask, 'fraud_flag'] = 1
        df.loc[forex_repeat_mask, 'fraud_type'] = 'CROSS_BORDER_SUSPICIOUS'

   
    FAR_PAIRS = {
        frozenset(['Mumbai', 'Delhi']),       frozenset(['Mumbai', 'Bangalore']),
        frozenset(['Mumbai', 'Chennai']),     frozenset(['Bangalore', 'Delhi']),
        frozenset(['Bangalore', 'Hyderabad']),frozenset(['Kolkata', 'Mumbai']),
        frozenset(['Kolkata', 'Delhi']),      frozenset(['Hyderabad', 'Delhi']),
        frozenset(['Hyderabad', 'Mumbai']),   frozenset(['Chennai', 'Delhi']),
        frozenset(['Ahmedabad', 'Delhi']),    frozenset(['Ahmedabad', 'Bangalore']),
        frozenset(['Pune', 'Delhi']),         frozenset(['Nashik', 'Delhi']),
        frozenset(['Surat', 'Delhi']),        frozenset(['Nagpur', 'Bangalore']),
        frozenset(['Nagpur', 'Delhi']),       frozenset(['Thane', 'Delhi']),
        frozenset(['Kolhapur', 'Delhi']),     frozenset(['Ahmedabad', 'Chennai']),
    }
    df_geo = df.sort_values(['sender_acc', 'timestamp'])
    geo_indices = set()
    for sender, grp in df_geo.groupby('sender_acc'):
        if len(grp) < 2:
            continue
        grp = grp.sort_values('timestamp').reset_index()
        rows = grp.to_dict('records')
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                tdiff = (rows[j]['timestamp'] - rows[i]['timestamp']).total_seconds() / 60
                if tdiff > 90:
                    break
                if frozenset([rows[i]['city'], rows[j]['city']]) in FAR_PAIRS:
                    geo_indices.add(rows[i]['index'])
                    geo_indices.add(rows[j]['index'])
    for idx in geo_indices:
        if df.loc[idx, 'fraud_flag'] == 0:
            df.loc[idx, 'fraud_flag'] = 1
            df.loc[idx, 'fraud_type'] = 'GEO_JUMP_FRAUD'

    return df[['txn_id', 'fraud_flag', 'fraud_type']]


if __name__ == "__main__":
    test2 = pd.read_csv('TEST_DATASET_1.csv')
    test4 = pd.read_csv('TEST_DATASET_2.csv')

    print("Running fraud detection on Dataset 1 (Test)...")
    results2 = detect_fraud(test2, "Dataset1")
    print(results2['fraud_type'].value_counts())
    print(f"Total fraudulent transactions flagged: {results2['fraud_flag'].sum()}\n")

    print("Running fraud detection on Dataset 2 (Test)...")
    results4 = detect_fraud(test4, "Dataset2")
    print(results4['fraud_type'].value_counts())
    print(f"Total fraudulent transactions flagged: {results4['fraud_flag'].sum()}")

    # Save output
    results2.to_csv('output_dataset1.csv', index=False)
    results4.to_csv('output_dataset2.csv', index=False)
    print("\nResults saved to output_dataset1.csv and output_dataset2.csv")