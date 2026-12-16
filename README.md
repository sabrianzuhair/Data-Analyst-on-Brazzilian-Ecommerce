# Late deliveries, not prices, drive bad reviews at a Brazilian marketplace

An end-to-end analysis of ~99,000 orders from Olist, a Brazilian e-commerce marketplace (2016–2018): data cleaning, exploratory analysis, hypothesis testing, customer segmentation, and an interactive Streamlit dashboard.

**[Open the live dashboard →](https://data-analyst-on-brazzilian-ecommerce-afbfg3chsvx3gnxery2nvx.streamlit.app/)**

**Headline result:** a late order has **5.1x the odds of getting a 1–2★ review**, even after controlling for price, freight, basket size, and region. Price and freight cost barely matter.

![Average review by delivery delay](images/11_review_by_delay.png)

---

## Business questions

1. How did sales grow, and where does revenue come from?
2. How reliable is delivery, and where does it fail?
3. What drives customer satisfaction?
4. Which customer groups should marketing and customer service prioritize?

## Key findings

| Area | Finding |
|---|---|
| **Growth** | Orders grew **+137%** (Jan–Aug 2018 vs. the same months of 2017), but average order value stayed flat at ~R$160. Growth came from more customers, not bigger baskets. |
| **Delivery** | Median delivery is **10 days** against a median promise of **23 days**, so most orders arrive early. Still, **8.1%** arrive late, rising to **21%** in March 2018 after the demand peak. |
| **Geography** | SP, RJ and MG place **66.5%** of orders. Customers in the North wait **up to 3.5x longer** than in São Paulo (26 vs. 7 days median). |
| **Satisfaction** | On-time orders average **4.29★**; late orders **2.56★** (difference 1.73★, 95% CI 1.69–1.77). After ~1 week late, scores bottom out near 1.7★. |
| **Split shipments** | Orders with items from several sellers have **5.7x** the odds of a bad review, a driver the EDA alone did not reveal. |
| **Retention** | Only **3%** of customers ever place a second order. |
| **Segments** | One group of customers (*Dormant Big Spenders*) is 27% of the base but **49% of revenue**. One in six customers is *unhappy* (avg 1.5★), a group that standard RFM segmentation misses. |

<table>
  <tr>
    <td><img src="images/16_logit_odds_ratios.png" alt="Odds ratios for a bad review"></td>
    <td><img src="images/21_cluster_shares.png" alt="Customer segments: share of customers vs. revenue"></td>
  </tr>
</table>

## Recommendations

1. **Fix delivery where it fails, not everywhere.** Orders delivered early score the same as orders delivered just on time (4.2–4.3★), so faster delivery adds little. Preventing late ones matters. Prioritize carriers and regional stock for the Northeast (AL, MA, CE, BA).
2. **Add carrier capacity before demand peaks.** Late rates spiked in Nov 2017 (14%) and Mar 2018 (21%), following Black Friday and the Q1 surge.
3. **Consolidate multi-seller orders**, or tell customers upfront that the order arrives in several packages.
4. **Convert recent happy buyers into repeat buyers** with a second-purchase offer within 90 days, while satisfaction is high.
5. **Win back Dormant Big Spenders**, and run service recovery for Unhappy Customers *before* marketing to them again.
6. **Test local fulfilment with a real experiment.** A randomized test aiming to cut the late rate by 2 percentage points needs ~2,500 orders per group, about 3–4 weeks of traffic.

## Approach

| Step | Notebook | What it does |
|---|---|---|
| 1. Cleaning | [`cleaning_dataset.ipynb`](Code/cleaning_dataset.ipynb) | Fixes types and typos, flags 203 orders with impossible date sequences, deduplicates reviews and geolocation, checks referential integrity, builds an `orders_master` table (1 row per order) |
| 2. EDA | [`eda.ipynb`](Code/eda.ipynb) | Sales trends, purchase timing, categories, regions, payments, delivery performance, reviews, retention, seller concentration |
| 3. Statistics | [`statistical_analysis.ipynb`](Code/statistical_analysis.ipynb) | Tests 7 hypotheses with Mann-Whitney U, chi-square, Kruskal-Wallis, bootstrap CIs, logistic regression, a two-proportion z-test, and power analysis, reporting effect sizes rather than p-values alone |
| 4. Segmentation | [`segmentation.ipynb`](Code/segmentation.ipynb) | Rule-based RFM segments plus K-Means (k = 5) on recency, frequency, monetary value, and review score, with an action plan per segment |
| 5. Dashboard | [`dashboard/app.py`](dashboard/app.py) | Streamlit app with filters by month and state, and CSV export of customer lists per segment |

**Two decisions worth noting**
- **Frequency is nearly constant** (97% of customers bought once), so standard RFM quintiles break down. Frequency is used as a repeat flag, and review score is added to the clustering to capture satisfaction.
- **With ~95,000 orders, every test is "significant".** Conclusions are drawn from effect sizes (rank-biserial r, relative risk, odds ratios, Cramér's V), not from p-values alone.

## Dashboard

**Live:** [data-analyst-on-brazzilian-ecommerce.streamlit.app](https://data-analyst-on-brazzilian-ecommerce-afbfg3chsvx3gnxery2nvx.streamlit.app/)

[![Dashboard: delivery and reviews tab](images/dashboard_delivery.png)](https://data-analyst-on-brazzilian-ecommerce-afbfg3chsvx3gnxery2nvx.streamlit.app/)

Three tabs (**Sales**, **Delivery & reviews**, **Customer segments**) share one filter row. Chart titles are recalculated for the current filter, e.g. selecting the state AL changes the headline to *"24.0% of delivered orders arrived late…"*.

## Run it locally

```bash
git clone https://github.com/sabrianzuhair/Data-Analyst-on-Brazzilian-Ecommerce.git
cd Data-Analyst-on-Brazzilian-Ecommerce
pip install -r requirements.txt

streamlit run dashboard/app.py
```

The dashboard reads the cleaned Parquet files already included in `Dataset/cleaned/`.

To reproduce the full pipeline, install the notebook dependencies with `pip install -r requirements-notebooks.txt`, download the [Olist dataset from Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), extract the CSVs into `Dataset/brazzilian_Ecommerce/`, then run the notebooks in order: cleaning → EDA → statistical analysis → segmentation.

## Project structure

```
├── Code/
│   ├── cleaning_dataset.ipynb
│   ├── eda.ipynb
│   ├── statistical_analysis.ipynb
│   └── segmentation.ipynb
├── dashboard/
│   └── app.py
├── Dataset/
│   ├── brazzilian_Ecommerce/   # raw CSVs from Kaggle (not in the repo)
│   └── cleaned/                # Parquet outputs used by the notebooks and dashboard
├── images/                     # charts exported by the notebooks
├── .streamlit/config.toml      # dashboard theme
├── requirements.txt            # dashboard dependencies (used by Streamlit Cloud)
└── requirements-notebooks.txt  # full environment for the notebooks
```

## Tools

Python · pandas · NumPy · DuckDB (SQL on Parquet) · SciPy · statsmodels · scikit-learn · Matplotlib · seaborn · Plotly · Streamlit

## Limitations

- The data is observational, so findings are associations, not proven causes. The proposed A/B test is how to confirm the delivery effect.
- Reviews exist only for customers who chose to leave one.
- Months with very few orders (late 2016, Sep–Oct 2018) are excluded from trend analysis.
- Customer recency is measured against the last date in the data (September 2018).

## Data

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) on Kaggle. Released by Olist under CC BY-NC-SA 4.0, with company and partner names anonymized.
