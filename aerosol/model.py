"""Physical constants and anchors shared by the particle modules."""

PARAMS = dict(
    al_to_al2o3=1.889,          # stoichiometry (101.96 / 53.96)
    # residence (burden / flux) for emission at 60-70 km, Maloney et al. 2025, Table 1
    tau_small=3.5,              # yr, 10 nm emission (3.35-3.86)
    tau_100nm=2.3,              # yr, 100 nm emission
    lw_per_tg=dict(c=0.19 / 3.82),   # W/m2 per Tg, Vattioni et al. 2025, 5 Tg/yr of 240 nm alumina, burden 3.82 Tg
    T_strat=215.0,              # K
    rho_air=0.081,              # kg/m3 at 50 hPa, 215 K
    m_strat=0.15 * 5.15e18,     # kg of air in the stratosphere (~15% of the atmosphere)
)
