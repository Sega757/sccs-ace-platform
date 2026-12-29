# Theory of operation

## Metacognitive pause and Shannon entropy

During next-token proposal, the System 0 Meta-Arbiter tracks the Shannon entropy of the vocabulary
probability mass:

$$H(X) = -\sum_{i=1}^{N} P(x_i) \log_2 P(x_i)$$

When $H(X) > \tau_{\text{high}} = 2.20$ (or the process-reward score drops below 0.80) the system
triggers a **Metacognitive Pause**. Directional Consistency Uncertainty,
$\mathrm{DCU} = 1 - \lVert \bar v \rVert$ where $\bar v$ is the mean of the unit-normalized embeddings,
above 0.65 routes to the Linguistic Facade. Implemented in `core/src/sccs_core/arbiter.py`.

## Huber-loss noise sterilization

`chronos_logos.py` estimates a robust baseline with iteratively re-weighted least squares (5 iterations,
start at the median) using Huber weights, $\delta = 1.35$ by default:

$$\mathcal{L}_{\delta}(a) = \begin{cases} \tfrac{1}{2}a^2 & |a| \le \delta \\ \delta\left(|a| - \tfrac{1}{2}\delta\right) & |a| > \delta \end{cases}$$

Outliers beyond $\delta$ are down-weighted by $\delta / |a|$, so anomalous spikes have linear rather than
quadratic influence on the baseline. The mean Huber loss of the final residuals is returned as
`huber_residual_delta`.

## Proof of Sampling (PoSP)

In multi-agent setups, honesty is enforced by random audits. With challenge probability $p$, computation
cost $C$, reward $R$, slashed stake $S$ and adversary ratio $r$:

- **What the code computes** (`posp_consensus.py`):
  $p_{\min} = \dfrac{C\,(1-r)}{R + S}$, then adds a 0.01 safety margin (capped at 1).
- **What the original README stated**: $p > \dfrac{C}{R + S(1-r)}$.

> **Open question:** these two expressions are not equivalent. The code was kept as-is while the
> derivation is confirmed; decide which is the intended model and align code, tests and this page.
> Tests pin the current code behavior (`core/tests/test_posp.py`).
