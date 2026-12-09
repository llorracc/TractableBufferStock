---
title: A Macroeconomic Interpretation of the Tractable Buffer Stock Model
numbering:
  headings: true
math:
  '\hideSup': '{}'
---

% Generated from TractableBufferStock-Macro.tex by tex2myst.py. Don't edit this file: edit the book's page, carry the
% change to the .tex, and run ./tex2myst.py. The math keeps its macros: myst.yml takes the shared
% ones from the registry in @resources (notation/econark-math.yml), and the frontmatter above the
% handout's own, from @local/TractableBufferStock.sty.

Loosely following {cite:t}`cjSOE` (with some simplifications), this note extends the model of [A Tractable Model of Buffer Stock Saving](TractableBufferStock.md) to analyze macroeconomic dynamics in a
small open economy with a large number of individuals, where the
population statistics reflect the fulfillment of individual consumers'
*ex ante* expectations; for example, exactly proportion $\urate$
of households who are employed in period $t$ become “unemployed” before
$t+1$, so that the aggregate labor supply of the “active” (still employed) members of a generation
evolves according to

```{math}
\PopnLvl_{t+1,t} = \erate \PopnLvl_{t,t}
,
```

:::{margin}
(TractableBufferStockMacro-FigureNotebook)=
The handout's [notebook](https://github.com/llorracc/TractableBufferStock/blob/main/TractableBufferStock.ipynb) draws these figures: run it in [JupyterLite](https://intertemporal-choice.github.io/lite/notebooks/index.html?path=TractableBufferStock.ipynb), [Colab](https://colab.research.google.com/github/llorracc/TractableBufferStock/blob/main/TractableBufferStock.ipynb) or [Binder](https://mybinder.org/v2/gh/llorracc/TractableBufferStock/main?labpath=TractableBufferStock.ipynb).
:::

where the first subscript denotes the date being examined and the second denotes
the period of birth of the generation being examined.

We make strong assumptions that permit straightforward aggregation. The first such assumption is that newly unemployed households immediately migrate out of the
country (think of British retirees moving to southern
Spain).
This means that macroeconomic variables will reflect only the circumstances of
employed consumers, rather than a blend of the employed and the unemployed.

:::{margin}
The qualitative story is the same if the unemployed stay at home and live off their savings: they spend a constant proportion of their resources, so accounting for them is straightforward but complicates the exposition. {cite:t}`cjSOE` model a stay-at-home unemployed population.
:::

Each person is part of a single “generation” of households born at the
same time, and every new generation is larger by the factor $\PopnGroFac$
than the newborn generation in the previous period:

```{math}
\PopnLvl_{t+1,t+1} = \PopnGroFac \PopnLvl_{t,t}
.
```

We assume that total production by the (surviving) members of a generation grows by
the factor $\WGroFac$ every period.  If total production is to grow
despite a shrinking number of surviving members of the generation,
production *per active capita* must grow by $\WGroFac/\erate$, as the handout's [growth of individual labor productivity](#eq:TBS-meanPreserve) provides.

Consider the economy in some period 0 in which the size of the newborn population
and the wage rate have been normalized to $\PopnLvl_{0,0} = \Wage_{0} = 1$, and index each generation by its age $\age$, the number of periods since its birth. If the economy was created $\bar{\age}$ periods before period 0, so that its oldest generation has age $\bar{\age}$, the ratio of the total population to the population
of newborns will be

```{math}
1 + (\erate/\PopnGroFac)+ (\erate/\PopnGroFac)^{2}+ ... +(\erate/\PopnGroFac)^{\bar{\age}} = \left(\frac{1-(\erate/\PopnGroFac)^{\bar{\age}+1}}{1-(\erate/\PopnGroFac)}\right)
```

whose limit as $\bar{\age} \rightarrow \infty$ is a finite number so long as $\erate/\PopnGroFac < 1$.  We assume that the population grows, $\PopnGroFac > 1$; since $\erate < 1$, that ensures both this and, below, a finite total labor income.

Relative to the labor income of period 0's newborn cohort ($\PopnLvl_{0,0} \Wage_{0} = 1$),
the total labor income in period 0 of the generation born in period $-1$ is $\PopnGroFac^{-1}$; the sum of the incomes of all of the two-period-old individuals is $\PopnGroFac^{-2}$, and so on; total labor income for all generations in the economy in period 0 is

```{math}
:label: eq:TBS-LabIncTot
1 + \PopnGroFac^{-1}+ \PopnGroFac^{-2}+ ...+\PopnGroFac^{-\bar{\age}} = \left(\frac{1-(\PopnGroFac^{-1})^{\bar{\age}+1}}{1-\PopnGroFac^{-1}}\right)
,
```

which is finite because $\PopnGroFac>1$.
The *proportion* of aggregate income accounted for by a generation
born at any specific moment declines toward zero as time passes (old generations never die,
they just fade away).

In the balanced growth equilibrium, the growth factor for aggregate population
will therefore be $\PopnGroFac$ and output per capita will increase by $\WGroFac$ per period.  Total
labor income therefore grows by $\PopnGroFac \WGroFac.$

(sec:TractableBufferStockMacro-Stakes)=
## Stakes

We now examine this model under two assumptions about the initial
“stake” of newborns in the economy.  (We use “stake” to designate a
transfer received by newborns).  This is explicitly *not* an
inheritance, as we have assumed that individuals have no bequest
motive and newborns are unrelated to anyone in the existing
population.  Our motivation is to make the model more tractable,
rather than to represent an important feature of the real world; the model without a “stake” can only be solved by simulation, and {numref}`fig:TBS-SOENoStakescPath` shows how its aggregate consumption evolves when households start with no wealth.

(sec:TractableBufferStockMacro-StakeRepAgent)=
### A “Stake” That Yields a Representative Agent

We first consider a version of the model in which an exogenous
redistribution program guarantees that the behavior of employed households can
be understood by analyzing the actions of a “representative employed agent.”

If a benevolent source outside the economy were to provide every newborn with an initial
transfer upon birth of size $\bTrgNrm^{\hideSup}$, then the newborn's total monetary resources
would be

```{math}
\begin{aligned}
\mNrmE_{t,t} & = \bTrgNrm^{\hideSup} + 1
\\ & = \mTrgNrm^{\hideSup}
.
\end{aligned}
```

Thus, per-capita market resources for members of the newborn generation
would be exactly equal to the target level of market resources for a
person anticipating the future path of labor income that the members of the newborn
generation actually anticipate (which is the same as the future path
anticipated by all other generations as well).

If such a transfer policy had been in place forever, the economy at every
point in time would consist of employed households whose consumption had
been equal to its steady-state value ${\cNrm}^{\EmpLbl}$ for their whole lives.  That is, every
individual agent in this economy would be identical in their *ratio* of consumption,
market resources, etc. to permanent labor income.
The behavior of any individual would therefore be fully captured by the behavior
of a representative employed agent.

:::{margin}
The *level* of permanent labor income will differ for different households, depending on their age and accumulated wage seniority; the circumstances of individuals are identical only after their problem has been normalized by their varying levels of permanent labor income.
:::

The foregoing scenario assumed that the “stake” is provided by a mysterious
“benevolent source outside the economy.”  Fortunately, there is an
easy way to eliminate this problematic assumption: Assume that the
stakes are financed by a wage tax.

The size of the required tax rate is calculated as follows.  The total size
of the resources transferred to the newborn generation must be

```{math}
\check{\BLvl}^{\EmpLbl}_{t,t} = \check{\bNrm}^{\hideSup} \PopnLvl_{t,t} \check{\Wage}_{t}
```

where

```{math}
\check{\Wage}_{t} = \left(1-\taxRte\right)\Wage_{t}
```

is the after-tax wage rate for the economy as a whole (and $\check{\bNrm}^{\hideSup}$ is the steady state target ratio of bank balances to after-tax wages).

From {eq}`eq:TBS-LabIncTot`, the ratio of total aggregate labor income
to the labor income of the newborn generation is

```{math}
\left(\frac{1}{1-\PopnGroFac^{-1}}\right)
```

so, since the stake is $\check{\bNrm}^{\hideSup}$ times the after-tax wage, the aggregate wage tax rate required to finance a “stake” of size $\check{\bNrm}^{\hideSup}$ for
newborns is given by

```{math}
\begin{aligned}
\check{\bNrm}^{\hideSup}(1-\taxRte) & = \left(\frac{\taxRte}{1-\PopnGroFac^{-1}}\right)
\\ \taxRte & = \left(\frac{(1-\PopnGroFac^{-1})\check{\bNrm}^{\hideSup}}{1+(1-\PopnGroFac^{-1})\check{\bNrm}^{\hideSup}}\right)
.
\end{aligned}
```

Note, however, that in an economy where this tax has existed forever, the consequence
of the tax is effectively just a permanent reduction in after-tax labor income by proportion $\taxRte$, compared to its value in the absence of the tax.
Given the homotheticity of the model, a permanent rescaling by a constant
factor leaves the scaled version of the individual's problem (and its solution)
unchanged.  Thus we can conclude not only that a representative agent exists
in this economy, but that the steady-state characteristics of the
representative agent's problem are identical (in ratio form) to the
characteristics of the unrescaled individual's problem; that is,
$\check{\cFunc}(\mNrm) = \cFunc^{\EmpLbl}(\mNrm)$, $\check{\bNrm}^{\hideSup} = \bTrgNrm^{\hideSup}$, and so on.

Matters are not much more complicated outside the balanced growth
steady state, so long as we assume that the government always
transfers the amount $\check{\bNrm}^{\hideSup}$ to newborn households, financed by
the tax $\taxRte$ derived above.  Consider, for example, an economy that
was in steady-state equilibrium leading up to period $\prdt$, and at
the beginning of $\prdt$ there is a sudden realization that future
growth rates will be higher than those anticipated and experienced in
the past: $\Alt{\WGroFac} > \WGroFac$ after $\prdt$.  Since expected
growth rates affect $\bTrgNrm^{\hideSup}$, the tax rate must be immediately and
permanently changed so that the generations born after $\prdt-1$
receive a “stake” of the proper new size.  This change in $\taxRte$ has
two consequences for the generations that survive from periods prior
to $\prdt$.  Under the old tax rate, they would have experienced
$\bNrmE_{t} = \bLvl_{t}/((1-\taxRte)\Wage_{t}) = \bTrgNrm^{\hideSup}$; the change in
expectations has no effect on $\bLvl_{t}$ or $\Wage_{t}$ but changes
the tax rate to $\Alt{\taxRte}$.  Thus these households will have an
actual resource ratio that differs from its new target value, $\bNrmE_{t} \neq \Alt{\bTrgNrm}^{\hideSup}$, both because the after-tax income scaling factor
has changed and because the target ratio has changed from $\bTrgNrm^{\hideSup}$
to $\Alt{\bTrgNrm}^{\hideSup}$.

However, if we started out in steady-state, the *ratio* problem of every
member of the continuing-employed population is identical to that of every
other such household (though, again, their masses differ depending on age, etc); as a result, the dynamics of the economy are fully captured
by keeping track of the relative weights in the economy of the (gradually diminishing) “representative shocked agent” and the (gradually increasing) “representative new agent”
whose behavior is locked at its steady-state value.

:::{margin}
If the economy has experienced multiple shocks, it will be necessary to retain a complete history of the shocks in order to compute the properly population-weighted dynamics. This is not too hard to do, if we start with the assumption that the economy started at its balanced growth equilibrium before the shocks began to arrive.
:::

{numref}`fig:TractableBufferStockMacro-SOEStakescPath` illustrates the
dynamics in this economy using an experiment identical to the handout's [final experiment](#sec:TBS-FinalExperiment) for the individual's problem: In period 0 there is a one-off
decline in the future discounting rate (assuming the economy was in
steady state before period 0).  In that experiment, each individual
consumer's consumption function shifted down, and consumption
experienced a discrete jump downward, because the agent became more
patient.  Here, there is a modest further effect: With
more-patient consumers, the tax rate that the government sets to finance a transfer
of $\bTrgNrm^{\hideSup}$ to the newborns must be larger (so that the ratio of initial assets to
after-tax income is larger).  The higher tax also lowers the after-tax income of the households alive at the change, so they start from $1+\bTrgNrm^{\hideSup}(1-\taxRte)/(1-\Alt{\taxRte})$, a little above the old target, as the figure shows.  Qualitatively, the
dynamics are indistinguishable from the individual consumer's dynamics
obtainable without working through the extra complication involved in
accounting for the “stakes.”

```{figure} Figures/SOEStakescPathAfterThetaDropPlot.png
:label: fig:TractableBufferStockMacro-SOEStakescPath
:class: note-under

Aggregate $\CNrm$ in a Small Open Economy Before and After $\discRte$ Decline

Note: With stakes, aggregate consumption behaves like an individual's: it drops, then rises to a higher ratio. [[live version]](#TractableBufferStockMacro-FigureNotebook)
```

(sec:TractableBufferStockMacro-NoStake)=
### No Stake

The polar alternative to assuming that newborns get a “stake” is to
assume that newborns enter the economy with zero assets.  Analysis of
this version of the model must be performed using simulation methods,
because households of different ages will have different levels of
assets.  (Because the consumption function is concave and has no closed form, aggregation cannot be done analytically.)

Our simulation procedure assumes that at date 0 the economy has existed forever (so
that the age distribution of relative populations and productivities are at their steady-state values), but saving has been impossible prior to
period 0.
With everyone's $\bNrmE_{t}=0$, the ratio of market resources to permanent labor income is the same for all individuals, whatever their age $\age$:

:::{margin}
In periods before 0, unemployment presumably would have meant immediate death by starvation; we think of this more as a starting point for the simulations than as a realistic description of a plausible economy.
:::

```{math}
\mNrmE_{0,-\age} = 1
.
```

The consumption ratio in period 0 is therefore $\cFunc(1)$ for every
household (regardless of age), while the
level of per-capita labor income for a generation of age $\age$ is $\erate^{-\age}$.  The population of
such workers is $(\erate/\PopnGroFac)^{\age}$, so aggregate consumption will
be given by the per-capita consumption ratio, multiplied by the
per-capita level of permanent income, multiplied by the population of
workers still alive:

:::{margin}
The absolute level of wages will have grown by $\WGroFac/\erate$ per period for these households since their birth, but we have normalized by the level of wages for period-0 newborns, which cancels the $\WGroFac$ from the expression.
:::

```{math}
\begin{aligned}
\CLvl_{0} & = \sum_{\age=0}^{\infty} \cFunc(1) \erate^{-\age} (\erate/\PopnGroFac)^{\age}
\\ & = \cFunc(1) \sum_{\age=0}^{\infty} \PopnGroFac^{-\age}
\\ & = \cFunc(1) \left(\frac{1}{1-\PopnGroFac^{-1}}\right)
.
\end{aligned}
```

The longer a generation lives, the more time it will have had to save toward
its target level of wealth; but newborns always begin life with no assets.  After period 0, therefore, age-heterogeneity in assets and consumption ratios creeps into the population.

The foregoing discussion contains (in some cases implicitly) all the
assumptions necessary to conduct a simulation of this economy.
{numref}`fig:TBS-SOENoStakescPath` shows the path of $\CNrm_{t}$, aggregate consumption as a ratio to aggregate labor income, starting from period 0 for an economy under the benchmark parameterization of [A Tractable Model of Buffer Stock Saving](TractableBufferStock.md).  The only extra parameter required beyond the handout's is $\PopnGroFac$; we choose $\PopnGroFac=1.01$ corresponding
roughly to the postwar population growth rate in the United States.

```{figure} Figures/SOENoStakescPath.png
:label: fig:TBS-SOENoStakescPath
:class: note-under

Path of Aggregate $\CNrm$ in a Small Open Economy Without Stakes From Date 0

Note: Starting with no wealth, aggregate consumption rises quickly toward its steady-state ratio as households build their buffer stocks. [[live version]](#TractableBufferStockMacro-FigureNotebook)
```
