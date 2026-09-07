import pandas as pd

from src import business


def make_transactions():
    return pd.DataFrame(
        {
            "user_id": [1, 2, 3, 4],
            "segment": ["premium_prospect", "premium_prospect", "student", "student"],
            "acquisition_channel": ["organic", "paid_social", "organic", "referral"],
            "country": ["UK", "UK", "Poland", "Poland"],
            "transaction_amount": [200.0, 220.0, 30.0, 35.0],
            "revenue": [2.4, 2.64, 0.36, 0.42],
            "acquisition_incentive_cost": [1.0, 12.0, 1.0, 8.0],
        }
    )


def test_segment_value_ranks_higher_spend_segment_first():
    result = business.segment_value(make_transactions())
    assert result.index[0] == "premium_prospect"


def test_channel_efficiency_computes_net_revenue():
    result = business.channel_efficiency(make_transactions())
    assert "net_revenue" in result.columns
    # paid_social: revenue 2.64 - cost 12.0 = negative net revenue
    assert result.loc["paid_social", "net_revenue"] < 0


def test_incentive_profitability_splits_channels():
    result = business.incentive_profitability(make_transactions())
    assert "paid_social" in result["unprofitable_channels"]
    assert "organic" in result["profitable_channels"]
