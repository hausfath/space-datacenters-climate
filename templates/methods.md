# Methodology and results

This document describes the model behind an analysis of the climate and ozone effects of orbital data centers, carried out by Zeke Hausfather for Carbon Brief. The results on this page are read from the files in [`data/`](https://github.com/hausfath/space-datacenters-climate/tree/main/data) when it is built. Where an input has no published source, it is described as an assumption or as our estimate.

## Scope

The analysis asks what would happen if SpaceX's stated goal of launching 100GW of computing capacity to orbit every year were met. It is a "what if" exercise and not a forecast. It covers:

- lifecycle greenhouse gas emissions per kilowatt-hour (kWh) of computing load, for orbital and ground-based data centers;
- soot from rocket launches and its effect on ozone;
- particles, nitrogen oxides and bromine from reentering satellites, and their effects on ozone and radiative forcing;
- the combined effect on global average surface temperature.

All results are medians with 5th to 95th percentile ranges in brackets, unless stated.

## Main results

### Lifecycle emissions, greenhouse gases only

For hardware built in {{lca_year}}, the first full year of a 500GW fleet. Emissions per kWh of computing load, in gCO2e/kWh, using 100-year global warming potentials.

{{table_lifecycle}}

The range drawn on the orbital bar in the chart runs from the low end of the 10kg/kW case to the high end of the 19kg/kW case, so it is wider than the 5-95% range for the central design mass.

Of the orbital total, launch accounts for about {{part_launch}}gCO2e/kWh, satellite manufacturing {{part_mfg}} and the computing hardware {{part_it}}. The orbital figure is lower than solar and batteries with 10% gas backup in {{p_backup}}% of draws, lower than wind and solar with the same backup in {{p_wind}}% and lower than the low-carbon grid in {{p_grid}}%.

![Lifecycle emissions](figures/03_lifecycle.png)

### Sensitivity of the orbital figure

One change at a time, in gCO2e/kWh.

{{table_sens}}

### Ozone loss in 2050

Loss of the global ozone column in the 100GW-a-year case, in %. For comparison, the depletion that remains today is roughly 2%, and the early-1990s peak was around 5%, both near-global figures relative to 1964-80 from the [2026 WMO assessment](https://ozone.unep.org/sites/default/files/2026-10/OA2026ExecSummary.pdf).

{{table_ozone}}

These are extrapolations. The launch soot in the higher-soot case exceeds the largest published simulation (100,000 tonnes a year) in {{beyond_proxy}}% of draws, the particle flux is about {{anchor_x}} times that in the largest published simulation of reentry alumina, and the particle surface area is about {{area_ratio}} times that in the geoengineering run it is scaled from.

![Ozone loss](figures/06_ozone.png)

### Radiative forcing and temperature

{{table_forcing}}

{{table_temp}}

![Net temperature effect](figures/09_temperature_net.png)

## Other figures quoted in the article

These follow from the results and inputs on this page, or from the sources linked.

| Figure | Value | How it is derived |
|---|---|---|
| Fleet against existing data centers | {{fleet_x}} times 2024 capacity, {{fleet_x30}} times 2030 | 500GW against around {{dc24}}GW installed in 2024 and {{dc30}}GW in 2030, in the base case of the [IEA's Energy and AI report](https://www.iea.org/reports/energy-and-ai). The IEA figures include cooling and other equipment and ours do not, so the like-for-like ratio is higher |
| Satellites in a 500GW fleet | {{n_sats}}m | 175kW average load each |
| Launch rate | {{day}} a day, one every {{mins}} minutes | {{launches}} launches a year |
| Methane burned by rockets | {{ch4_mt}}m tonnes a year | 1,130 tonnes per launch |
| Annual output of a solar panel in orbit | {{pv_x}} times one on the ground | {{pv_orbit}}kWh per kW in orbit (1.2kW of panel per kW of load, running all year) against {{pv_ground}}kWh on the ground. Counting only the 85% of computing assumed to be delivered, {{pv_x_low}} times |
| Eclipses in dawn-dusk orbits | Up to {{ecl_500}} minutes per orbit | They occur around one solstice each year, on about {{ecl_days_500}} days at 500km and {{ecl_days_1002}} days at 1,002km (our calculation) |
| Emissions in 2050 from a 500GW fleet, MtCO2e | Orbit {{em_orbit}}; gas {{em_gas}}; decarbonizing mix {{em_mix}}; solar and batteries with 10% gas backup {{em_backup}}; low-carbon grid {{em_grid}} | Medians. Gas is {{em_ratio}} times orbit |
| Debris against natural meteoric material | About {{met_lo}} to {{met_hi}} times | {{mass_mt}}m tonnes a year against 20,000 (the upper end of the range quoted in [Maloney et al., 2025](https://doi.org/10.1029/2024JD042442)) and 3,000 (our estimate of the share that vaporizes, from the total in [Carrillo-Sánchez et al., 2020](https://doi.org/10.1016/j.icarus.2019.113395)) |
| Aluminum against the natural input | About {{al_x}} times ({{al_x_lo}}-{{al_x_hi}}) | About {{al_t}} tonnes of aluminum vaporized and oxidized a year, against about 20 tonnes from meteoroids in [Murphy et al. (2023)](https://doi.org/10.1073/pnas.2313374120) |
| Surface area of open against compact particles | {{shape_x}} times | Ratio of medians in 2050 |
| Soot-only ozone loss at 2.5g/kg | {{soot_hi}} | Fits to Maloney et al. (2022) and Tsigaridis et al. (2024) |
| Persistence of soot-only ozone loss | {{soot_60}}% in 2060; if launches stop in that year, {{soot_65}}% in 2065 and {{soot_70}}% in 2070 | Median of the higher-soot case. At a constant launch rate the loss levels off and does not accumulate |
| Launch rate against published simulations | {{launch_x}} times the largest | 10,000 methane rocket launches a year in Tsigaridis et al. (2024) |
| Cooling from compact particles alone | {{cool50}}°C in 2050, {{cool2100}}°C in 2100 | Medians. The 2100 value is {{cool_x}} times the warming from the fleet's greenhouse gases |
| Water vapor emitted above 15km | {{wv_mt}}m tonnes a year | Equal to the 146m tonnes from the 2022 Hunga eruption ([Millán et al., 2022](https://doi.org/10.1029/2022GL099381)) about every {{wv_years}} years |

Near-global ozone is [projected](https://ozone.unep.org/sites/default/files/2026-10/OA2026ExecSummary.pdf) to return to 1980 values around 2040 as chlorine declines, without any contribution from orbital data centers.

## Deployment scenario

Deployment follows the milestones in the [Federal Communications Commission's order](https://docs.fcc.gov/public/attachments/DA-26-1273A1.txt) of 25 November 2026: a first satellite by 2033, 10% of the constellation by 2035, 50% by 2038 and all of it by 2040. From 2040 the scenario launches 100GW of computing capacity a year, the goal stated in SpaceX's [prospectus](https://www.sec.gov/Archives/edgar/data/1181412/000162828026040364/spaceexplorationtechnologib.htm). Each satellite is retired after five years (range 3-8), which is the design life in SpaceX's application as [reported](https://tech.yahoo.com/science/articles/spacexs-orbiting-data-centers-could-163711476.html) by PCMag. This gives a 500GW fleet, {{mass_mt}}m tonnes launched and {{launches}} launches a year.

| Input | Central | Range | Basis |
|---|---|---|---|
| Satellite mass, kg per kW of average computing load | 13.3 | 10 and 19 as alternatives | "75 kW / ton" on SpaceX's [AI1 page](https://www.spacex.com/spacexsi/starmind), taken on the 175kW average load, with "ton" read as a metric tonne. 10 is the prospectus target; 19 takes 75kW per tonne on the 250kW peak load |
| Satellite life, years | 5 | 3-8 | Central value from SpaceX's application; range is an assumption |
| Share of rated computing delivered | 85% | 75-92% | Assumption, to allow for failures in a fleet that cannot be serviced |
| Orbit | All dawn-dusk sun-synchronous | Half in 30-degree orbits as a sensitivity | The more favorable case for orbital computing |
| Solar array, kW per kW of computing | 1.2 | 1.0-1.43 | 210kW array over 175kW average load, both on the AI1 page. The range runs from an array matching the average load to one sized for the 250kW peak |
| Battery, kWh per kW of computing | 1.4 | fixed | A 30-minute eclipse at 40% depth of discharge, with a 15% margin. The longest eclipse in these orbits is {{ecl_500}} minutes at 500km and {{ecl_1002}} at 1,002km (our calculation) |
| Share of retired satellites that reenter | 100% | 20% as a sensitivity | The FCC deferred SpaceX's request to dispose of satellites above 600km in other ways |

SpaceX has not published a satellite mass, and says in the prospectus that it is still being refined. In the 30-degree sensitivity, satellites carry 55% more solar panel and 2.5 times the battery, and either stay at the 4,000kg limit in a September 2026 filing or carry an extra 15-25kg/kW, which would exceed it.

![Orbital capacity](figures/01_scale.png)

![Launches a year](figures/02_launches.png)

## Launch

The rocket is the version of Starship in the [FAA's environmental assessment](https://www.faa.gov/media/94346), with 3,700 tonnes of propellant in the booster and 1,500 tonnes in the ship at 3.6 parts oxygen to one of methane. That is 1,130 tonnes of methane and 4,070 tonnes of oxygen per launch.

| Input | Central | Range | Basis |
|---|---|---|---|
| Payload to sun-synchronous orbit, tonnes | 65 | 40-110 | Our estimate from the rocket equation. SpaceX states a target of 100 tonnes to low orbit but has published no figure for these orbits |
| Payload limit from bay volume, tonnes | 85 | 75-100 | 82-85% fill of a 100-tonne capacity, [ICEF roadmap](https://www.icef.go.jp/roadmap/) |
| Flights per booster and ship | 20 and 10 | fixed | Assumption |
| CO2 from combustion | 2.75t per tonne of methane | fixed | Stoichiometry |
| Static fires and landing tests | +3% | 2-10% | Our estimate |
| Methane leakage in supply | 2.3% | 1.0-3.5% | [Alvarez et al. (2018)](https://doi.org/10.1126/science.aar7204) |
| Methane vented at the launch site | 3.3% of load | 1-5% | Derived from the [FAA's estimate](https://www.faa.gov/media/94346) of 35,051 tonnes of CO2e a year across 25 launches |
| CO2 from gas production | 0.25t per tonne of methane | 0.15-0.35 | Assumption |
| CO2 from liquefaction | 0.37t per tonne of methane | 0.20-0.50 | [ICEF roadmap](https://www.icef.go.jp/roadmap/) |
| Electricity for oxygen | 0.67MWh per tonne | 0.5-0.9 | Assumption |
| Carbon intensity of that electricity | 0.30tCO2e/MWh | 0.05-0.45 | Assumption |
| Dry mass of booster and ship, tonnes | 250 and 130 | ±30% | Assumption; not published by SpaceX |
| Vehicle manufacturing | 30kgCO2e per kg | 20-50 | Assumption |
| Refurbishment per flight | 2% of manufacturing | 1-3% | Assumption |

## Manufacturing

**Solar panels** have the same manufacturing emissions per kW in any year, in orbit and on the ground. They fall linearly from 634kgCO2e per kW in 2026 (584-801) to 500 in 2050 (400-700, never above the starting value) and are constant after that. The median for the {{lca_year}} build year is {{pv_2045}}.

The starting value is for a complete utility-scale system and comes from a forthcoming harmonized review of electricity lifecycle studies by the author. It combines 350kgCO2e per kW for the module, based on the [International Energy Agency's 2026 inventory](https://doi.org/10.69766/wjte1771) and recent product declarations, with 284 for mounting, inverters, cabling, transport, upkeep and disposal. The upper end uses an [older inventory](https://doi.org/10.1016/j.spc.2024.06.014) for modules made with average Chinese grid power.

The 2050 value is an assumption. Published projections span a wide range. [Van der Hulst et al. (2024)](https://doi.org/10.1021/acssuschemeng.4c01952) give 11-13gCO2e/kWh in 2050 for Chinese-made silicon panels in a scenario limiting warming to about 2°C, equivalent to roughly 470-550kgCO2e per kW, though for rooftop systems that start from almost twice the value used here. Applying that study's percentage declines to our starting value, after removing the effect of longer panel lifetimes, gives about 280 in its 2°C scenario, 210 in its 1.5°C scenario and more than 420 without new climate policy. [Pehl et al. (2017)](https://doi.org/10.1038/s41560-017-0032-9) give the equivalent of around 245 at the yield used here. The sensitivity table includes 300 and 200.

**Batteries** are 60kgCO2e per kWh today in orbit (50-100, from [Peiseler et al., 2024](https://doi.org/10.1038/s41467-024-54634-y)). On the ground they add 32g per kWh discharged (24-34), from the same forthcoming review. Both fall linearly to 45% of today's value by 2050 (22-62%), based on [Xu et al. (2022)](https://doi.org/10.1016/j.resconrec.2022.106606), who find falls of 74-81% between 2020 and 2050 in a 2°C scenario and 49-52% without new policy, and on [Llamas-Orozco et al. (2023)](https://doi.org/10.1093/pnasnexus/pgad361), who find up to 38% from cleaner electricity alone.

**Other satellite hardware** is 20kgCO2e per kg (12-40), an assumption based on the materials involved, plus 5-10% for assembly and testing. It applies to the satellite's mass after the solar array, battery and computers are taken off, using our estimate of how the total divides between components. **Computing hardware** is 0.4 tonnes of CO2e per kW (0.3-0.6) in orbit and on the ground, based on [Google's figures](https://arxiv.org/abs/2502.01671) of 0.32-0.59 for its AI machines. It lasts as long as the satellite in orbit and is assumed to last six years on the ground.

Only solar panels and batteries are assumed to get cleaner over time. Rockets, satellite structures and computers are not, which is unfavorable to orbit.

## Ground-based options

- **Gas.** Combined-cycle plants use NREL's [harmonized](https://research-hub.nlr.gov/en/publications/life-cycle-greenhouse-gas-emissions-of-electricity-generated-from-4/) value of 486gCO2e per kWh generated, with methane leakage varied consistently with the rocket fuel. On-site turbines and engines are 40% efficient (33-46%, an assumption) with up to 3% of fuel methane unburned (an assumption).
- **Nuclear.** 13gCO2e/kWh, in line with NREL's harmonized value, with an assumed range of 5-20, plus 7.5% grid losses (an assumption).
- **Low-carbon grid.** The 2025 carbon intensity of electricity in France, 41gCO2e/kWh, with a range from Norway (28) to Finland (57), from [Ember's data](https://ourworldindata.org/grapher/carbon-intensity-electricity), plus 7.5% grid losses. This is an average for today's grids. It does not account for how a grid would respond to large new demand.
- **Solar and batteries with gas backup.** Least-cost systems meeting a flat load from two years of hourly output on five US grids, with 10% of electricity from gas, from the forthcoming review. The range includes the spread between the five grids.
- **Decarbonizing mix.** Gas supplies 60% of electricity in 2030, falling to 10% by 2060 (an assumption), with the rest from solar and batteries. Panels are built as demand grows and last 30 years. They produce 1,360kWh per kW a year, generate 1.5 units per unit delivered (1.3-2.0) and send 55% of electricity through batteries (45-65%); these are assumptions for a sunny site and a nearly constant load.

Data centers on the ground are assumed to draw 20% more power than their computers use (10-40%). Their computers are assumed to run at 95% of capacity, and the building adds 1gCO2e/kWh. Methane is converted at a 100-year global warming potential of 29.8, from the [IPCC's sixth assessment report](https://doi.org/10.1017/9781009157896.009). Ranges come from 40,000 Monte Carlo draws, mostly from triangular distributions.

![Annual emissions](figures/04_emissions.png)

## Launch soot and ozone

Soot emitted above 15km includes 50-65% of the booster's propellant burn (our estimate) and a varying share (0-100%) of the ship's, which is burned at much greater heights. It has a 3.4-year lifetime, the ratio of soot burden to emissions in [Maloney et al. (2022)](https://doi.org/10.1029/2021JD036373). Ozone loss is a power-law fit to Maloney et al. (2022) or to [Tsigaridis et al. (2024)](https://doi.org/10.2514/6.2024-2168), each used in half of the draws.

No measurement of soot from a methane rocket engine has been published. Two ranges are carried separately:

- **Clean engines**, 0.02-0.6g per kg of propellant, running up to the value [Callsen et al. (2026)](https://link.springer.com/article/10.1007/s12567-026-00760-w) calculate for a methane engine with film cooling. This is the base case, because Raptor is a closed-cycle engine for which the only published analyses predict little or no soot.
- **Higher soot**, 0.6-2.5g per kg. The top is the value implied by a [preprint](https://doi.org/10.22541/essoar.15011354/v1) by Marais and Barker on SpaceX's proposal, which has 79,000 tonnes of soot from 5,000 launches burning about 6,350 tonnes of propellant each (our division). This is an average over the whole flight, and the preprint has soot production rising with altitude, so the value in the stratosphere could be higher.

Capping the range at 2.5g/kg is a judgment. Tsigaridis et al. (2024) assume 7.5g/kg, a quarter of the value commonly used for kerosene engines. Running the range up to 7.5g/kg instead, soot alone would remove {{wide_soot}} of global ozone in 2050 and the combined loss with open particles would be {{wide_total}}.

Soot alone would remove 1% of global ozone in 2050 at {{be1}}g/kg, 2% at {{be2}}g/kg and 5% at {{be5}}g/kg. Above {{soot_end}}g/kg, launch soot passes 100,000 tonnes a year, the largest amount in the simulations the fits are based on, so losses are extrapolated. This applies to {{beyond_proxy}}% of draws in the higher-soot range.

A chemistry-only model without the heating effect of soot ([Ma, 2025](https://hdl.handle.net/1721.1/162406)) finds a small ozone increase from methane-rocket soot, a tenth or less of these losses. It is not netted off.

![Ozone loss against soot](figures/07_soot_curve.png)

## Reentry particles

Material that ablates enters a mesospheric reservoir and moves to the stratosphere with a lag of 0.3-1.5 years, an assumed range. The satellite's composition is our estimate for an aluminum-framed design with copper-rich electronics, checked against the generic satellite in [Schulz et al. (2025)](https://arxiv.org/abs/2510.21328) and listed in [`composition.csv`](https://github.com/hausfath/space-datacenters-climate/blob/main/aerosol/data/composition.csv). Each kilogram reentering yields 0.77kg of aluminum oxide (0.60-0.86), our estimate. That is equivalent to 90% of its aluminum being vaporized and oxidized (69-100%), and is then reduced by 0-15% for incomplete oxidation. Particle size responds to the burden through coagulation. Residence time follows [Maloney et al. (2025)](https://doi.org/10.1029/2024JD042442), at 3.5 years for the smallest particles.

Two shapes are treated as alternatives: compact particles, which scatter sunlight, and open aggregates of 10nm spheres, which scatter little. Optical properties are from Mie calculations. Forcing is anchored to [Vattioni et al. (2025)](https://doi.org/10.1038/s43247-025-02038-1), a study of alumina injection for solar geoengineering. Sunlight absorbed in the stratosphere is not counted in the forcing shown.

![Particle forcing](figures/05_particle_forcing.png)

**Surface chemistry.** Ozone loss on bare particle surfaces is scaled with surface area from the same study, using its central chemistry (1.3% at its reference area) or its upper limit based on the laboratory reaction rate of [Molina et al. (1997)](https://doi.org/10.1029/97GL01560) (9%), with equal probability. The laboratory rate is treated as an upper limit because, according to [Vattioni et al. (2023)](https://doi.org/10.1029/2023GL105889), it was measured with more than ten times the hydrogen chloride found in the stratosphere today. We have not checked this against the full text of the original paper.

**Acid coating.** The bare share of particle surface is one minus the ratio of the available acid film to a threshold of 0.5-5nm. The film is the stratospheric sulfur supply of 64,000-181,000 tonnes a year ([Kremser et al., 2016](https://doi.org/10.1002/2015RG000511)) spread over each year's new particle surface, less an uncertain share (0-100%) of the acid needed to neutralize metal oxides. At present acid levels, particles are partly or fully covered within a few weeks ([Vattioni et al., 2023](https://doi.org/10.1029/2023GL105889)). Coated surfaces are given a loss of 0.5-5% at 16 times the reference area. That loss and the film threshold are our judgment, informed by [Weisenstein et al. (2015)](https://doi.org/10.5194/acp-15-11835-2015), and have not been calculated. They set most of the low end of the combined range.

**Other routes.** Nitrogen oxides from reentry cause a loss of 0.5-3 thousandths of a Dobson unit per thousand tonnes a year, centered on [Larson et al. (2017)](https://doi.org/10.1002/2016EF000399). Bromine is scaled from the amount added to the stratosphere, with each bromine atom counted as 60 chlorine atoms. Heating by absorbing reentry particles is left out of the ozone results because its sign is uncertain.

**Combining effects.** The combined figure multiplies the fractions of ozone remaining after each effect. No model has simulated them together. Losses are percentages of a 300 Dobson unit global column.

**Other particle and ozone inputs.** These are sampled across the ranges shown.

| Input | Range | Basis |
|---|---|---|
| Residence time, relative to Maloney et al. (2025) | 0.5-1.5 times | Assumption |
| Width of the particle size distribution (geometric standard deviation) | 1.5-2.2 | Assumption |
| Share of the stratosphere the particles occupy | 25-100% | Assumption |
| Sunlight scattering, relative to Vattioni et al. (2025) | 1.0-1.9 times | Upper end from thin-layer theory, our estimate |
| Reduction in scattering for particles concentrated at high latitudes | 0.60-0.90 times | Assumption |
| Scattering by open aggregates, relative to compact particles | 2-14% | Our estimate |
| Infrared forcing, W/m2 per million tonnes of aluminum oxide in the stratosphere | 0.025-0.09 | Our estimate |
| Reduction in infrared forcing at high latitudes | 0.45-0.85 times | Assumption |
| Weight on sunlight absorption, relative to scattering | 0.38-1.22 | From half the value that matches Maloney et al. (2022), 0.76, to thin-layer theory |
| Increase in absorption at high latitudes | 1.2-1.8 times | Assumption |
| Exponent on particle surface area, central chemistry | 0.5-0.75 | Our estimate |
| Stratospheric chlorine in 2050, relative to 2026 | 50-90% | Assumption |
| Nitric oxide formed, kg per kg reentering | 0.06-0.40 | Assumption; applied to satellites and to 130-175 tonnes of ship per launch |
| Bromine content of satellites, by mass | 0.1-0.5% | Assumption |
| Share of bromine released | 40-95% | Assumption |
| Lifetime of bromine in the stratosphere, years | 2.5-4.5 | Assumption |
| Ozone loss per 100 parts per trillion of equivalent chlorine | 0.20-0.45% | Assumption |

## Temperature

Temperature uses [FaIR](https://docs.fairmodel.net/) v2.2.4 with the [fair-calibrate](https://doi.org/10.5194/gmd-17-8569-2024) v1.6.0 ensemble ({{n_fair}} members) on the CMIP7 "medium" scenario. Each result is the difference from the same background run, member by member, so it is a change against a world with no such data centers and not a change since pre-industrial times.

- CO2 and methane are added as emissions.
- The all-gas case, in temperature and in annual emissions, assumes efficient combined-cycle plants. On-site turbines and engines would emit about 50% more.
- Scattering and infrared forcing from reentry particles is applied directly.
- Soot and absorbing particles are applied as a surface-equivalent forcing. For each member, the low end reproduces at equilibrium the surface cooling of 0.19°C at 100,000 tonnes of soot a year in Maloney et al. (2022), and the high end is a slight warming.
- For the low-carbon grid and for solar with gas backup, all emissions are treated as CO2.
- Satellite life and payload are held at their central values in these runs, so the ranges are somewhat too narrow.

![Temperature if launches stop](figures/10_temperature_stop.png)

**Water vapor** is estimated separately and is not in the results above. Launches release 2.25 tonnes of water per tonne of methane. The amount emitted above 15km is assumed to stay for 2-5 years, raising stratospheric water vapor by {{wv_ppm}} parts per million in 2050. With a forcing of 0.05-0.24W/m2 per ppm, from a [study](https://doi.org/10.1126/sciadv.adl2842) of the Hunga eruption and [Solomon et al. (2010)](https://doi.org/10.1126/science.1182488), this adds {{wv_t}}°C by 2100. It is an order-of-magnitude estimate.

## Checks

- **Steady state.** At a constant 1m tonnes of reentry a year, the time-dependent particle model converges to a separate steady-state calculation with the same settings (`python scripts/atmos.py validate`).
- **Soot and ozone.** Fitted only to the two smaller runs in Maloney et al. (2022), the power law predicts a loss of {{ho_pred}} Dobson units in the largest run, against {{ho_pub}} published, an overestimate of {{ho_err}}%. The Maloney and Tsigaridis fits differ by about 25-55% where they overlap.
- **Particle surfaces.** Applied to Weisenstein et al. (2015), which it was not fitted to, and using that study's reaction rate and coating, the surface-area scaling gives {{ho_s1}}% against 3.7% published for 240nm particles, and {{ho_s2}}% against 5% for 80nm particles.
- **Ground options.** The gas and nuclear values match NREL's harmonized estimates by construction, so they are not an independent test.

## Limitations

- The stratospheric results extrapolate published simulations by up to two orders of magnitude. At this scale, neutralizing the metal oxides would take {{D}} times the sulfuric acid that reaches the stratosphere each year, a regime no model has simulated. They are indicative only.
- Stratospheric chlorine declines to 2050 and is then held constant, so ozone losses on particle surfaces later in the century would be smaller than in 2050 for the same satellite traffic.
- The surface effect of sunlight absorbed by reentry particles is divided by a factor of about 2.2. This is a modeling choice. Without it, that term would roughly double.
- Satellite mass, power and array size are SpaceX's own published figures for a design that has not flown.
- Many launch inputs are assumptions, as marked in the tables above.
- Not included: soot in the lower atmosphere, the effect of water vapor on ozone and mesospheric clouds, ground stations and launch-site construction, launch failures, propellant to reach disposal orbits, and changes in sky brightness from the satellites themselves.
- Taken from secondary reports and not from the original documents: the satellite life in SpaceX's application (PCMag), the 2050 solar value from Pehl et al. (2017) (Carbon Brief), the low end of the water vapor forcing range, and the 4,000kg satellite limit (Wccftech). The upper end of the battery range is from the abstract of Llamas-Orozco et al. (2023).
- The harmonized lifecycle review used for solar, storage and backup is not yet published.
