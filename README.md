# Portfolio construction and credit risk

**Which issuer contributes the most to a spread shock?** In this four-bond example, the largest holding accounts for 45% of market value but contributes the smallest loss. A 30% holding with twice the maturity contributes the most.

![Paired bars compare contributions to loss for four synthetic bonds in the portfolio and equal-weight benchmark](examples/credit.svg)

## Credit stress test

Each position is a fictional zero-coupon bond. The portfolio holds 25% in the two longer financial bonds, compared with 50% in the equal-weight benchmark. I hold the risk-free curve fixed and reprice directly, so the difference between exact and linear results is visible.

| Instantaneous spread move | Portfolio | Benchmark | Active | Duration estimate for portfolio |
| --- | ---: | ---: | ---: | ---: |
| All issuers +100 bp | −383.5 | −526.2 | +142.7 | −395.9 |
| Financials only +100 bp | −186.3 | −385.6 | +199.2 | −194.8 |

Values are signed basis points of initial market value. The chart shows loss magnitudes. The linear approximation overstates the parallel loss by 12.4 bp. The relative gain reflects the chosen weights and maturities. Neither scenario measures realized performance, default risk, liquidity or forecasting skill.

### Reproduce

Run from the repository root with Python 3.12. The example uses only the standard library and writes the chart next to the inputs.

```bash
python examples/credit.py
python -m unittest discover -s tests -v
```

[Input positions](examples/credit.csv) · [Repricing and chart](examples/credit.py) · [Controls](tests/test_credit.py)

For annual yield `y`, spread shock `s` in decimal units, and maturity `T` in years, price per unit of par is `(1+y)^(-T)`. Each contribution is the initial market weight times `((1+y)/(1+y+s))^T − 1`. The linear comparison uses `−T × s / (1+y)`. Sector contributions add to the parallel shock for this book.

## Research modules

| Stage | Implementation | Scope |
| --- | --- | --- |
| Selection | [Equities](src/portfolioConstruction/barra_equity_selector.py) · [Fixed income](src/portfolioConstruction/fixed_income_selection.py) · [Alternatives](src/portfolioConstruction/alternatives_selection.py) | Factor exposures, carry and spread momentum, price momentum |
| Allocation | [Return estimation and allocation](src/portfolioConstruction/asset_allocation_ml.py) | Linear forecasts and mean-variance weights |
| Risk | [Portfolio risk](src/portfolioConstruction/risk_management.py) · [Credit scenarios](examples/credit.py) | Historical tails, position limits and issuer contributions |

The credit example starts from explicit holdings. It runs independently of the archived [portfolio notebook](src/portfolioConstruction/Portfolio_Construct.ipynb), whose original input files are outside version control. The older package pins apply to the notebook work. No historical strategy results are inferred from this example.
