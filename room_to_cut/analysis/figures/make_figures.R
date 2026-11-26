# Figures ([internal file]). Presentation only: draws the tidy CSVs that
# make_inputs.py wrote from the stored record (findings.yaml, tag prereg-v2, run 2026-10-26)
# and, kept apart and labelled, the exploratory FRB/US fiscal-rule-off sensitivity
# (analysis/exploratory/frbus_fiscal_rule_off.yaml). No estimation, no model run. Usage:
#   Rscript room_to_cut/analysis/figures/make_figures.R [data_dir] [out_dir]
# Margins (preregistration/room_to_cut.md, section 2, lines 148-151): Δ1 = 0.25 pp of GDP,
# Δ2 = 0.5 pp of policy rate (threshold 0.8), Δ3 = 4 quarters or a gap ratio in [0.8, 1.25],
# Δ4 = a loss ratio of 1.25. The JST contrast has no margin. House rule (2026-11-23): ratios are shown
# as percent changes, 100(exp(x) - 1), on a log-ratio axis, so the margins are -20% and +25%.
source("R/figures/theme_paper.R")
suppressPackageStartupMessages(library(patchwork))

args <- commandArgs(trailingOnly = TRUE)
data_dir <- if (length(args) >= 1) args[1] else "room_to_cut/figures/data"
out <- if (length(args) >= 2) args[2] else "room_to_cut/figures"
D1 <- 0.25; D2 <- 0.5; D3Q <- 4; DLOG <- log(1.25)
blue <- AIL_OKABE_ITO[["blue"]]
verm <- AIL_OKABE_ITO[["vermillion"]]
rd <- function(f) utils::read.csv(file.path(data_dir, f), check.names = FALSE, encoding = "UTF-8")
num <- function(x, d = 2) sub("^-", "−", formatC(x, format = "f", digits = d))
cap <- function(...) paste(c(...), collapse = "\n")
PCOLS <- c("estimate", "median", "lower_0.9", "upper_0.9")
as_ratio <- function(d) { for (k in intersect(PCOLS, names(d))) d[[k]] <- exp(d[[k]]); d }
pct_lab <- function(r) sub("^-", "−", sprintf("%+.0f%%", 100 * (r - 1)))
ratio_margin <- function(mode) {
  m <- ail_mode(mode)
  list(ggplot2::annotate("rect", ymin = -Inf, ymax = Inf, xmin = 0.8, xmax = 1.25, fill = ail_mix(m$ink, m$paper, 0.09)),
       ggplot2::geom_vline(xintercept = 1, colour = ail_mix(m$ink, m$paper, 0.5), linewidth = 0.3))
}
ratio_axis <- function(breaks) ggplot2::scale_x_log10(breaks = breaks, labels = pct_lab)
ink_mix <- function(mode, w) ail_mix(ail_mode(mode)$ink, ail_mode(mode)$paper, w)
txt <- function(mode, w = 0.75) list(size = 8, size.unit = "pt", family = ail_font(),
                                     colour = ink_mix(mode, w))
BAND_NOTE <- "Bars: 90% band = stored 5th–95th percentile of the Monte Carlo (108 grid cells × 200 draws, cell-weighted); dot: median."
NO_DRAWS <- "50% and 95% bands and the draws themselves are not stored, so they are not drawn."
MODELS <- c("Rules", "NK", "FRB/US")

# ---- 1. H1: shock size D by import variant ----------------------------------------------------
h1v <- rd("h1_variants.csv")
h1b <- rd("h1_bands.csv")
qlab <- c(D = "D, confirmatory (preregistered label: smaller detected)",
          D_T = "Dᵀ, above-trend, secondary (no label)")
h1_rows <- rbind(
  data.frame(quantity = "D", y = h1v$variant, value = h1v$D, weight = h1v$weight),
  data.frame(quantity = "D_T", y = h1v$variant, value = h1v$D_T, weight = h1v$weight))
h1_band <- data.frame(quantity = h1b$quantity, y = "Weighted 90% band", estimate = h1b$median,
                      `lower_0.9` = h1b$`lower_0.9`, `upper_0.9` = h1b$`upper_0.9`, check.names = FALSE)
ylev <- rev(c("Weighted 90% band", h1v$variant))
h1_rows$y <- factor(h1_rows$y, levels = ylev); h1_band$y <- factor(h1_band$y, levels = ylev)
h1_rows$panel <- factor(qlab[h1_rows$quantity], levels = qlab)
h1_band$panel <- factor(qlab[h1_band$quantity], levels = qlab)
h1_fig <- function(mode) {
  ggplot() +
    ail_margin(D1, mode, axis = "x") +
    geom_vline(xintercept = -1, colour = ink_mix(mode, 0.55), linewidth = 0.3, linetype = "22") +
    ail_pointintervals(h1_band, blue, mode, x = "y", levels = 0.9, horizontal = TRUE) +
    geom_point(data = h1_rows, aes(value, y, size = weight), colour = ail_col(blue, mode)) +
    geom_text(data = h1_rows, aes(value, y, label = num(value)), vjust = -1.1,
              size = 8, size.unit = "pt", family = ail_font(), colour = ink_mix(mode, 0.75)) +
    scale_size_area(max_size = 3.2, guide = "none") +
    facet_wrap(~panel, ncol = 1) +
    scale_x_continuous(limits = c(-1.25, 0.3), breaks = seq(-1.25, 0.25, 0.25)) +
    scale_y_discrete(expand = expansion(add = c(0.6, 0.9))) +
    labs(title = "Shock size D, net of imports, by import variant",
         x = "D = ρ2001 × AI run-up − 2000–02 fall B (pp of GDP)", y = NULL,
         caption = cap(
           "Dots: the five stored import variants (area ∝ weight 1/3, 1/3, 1/9 × 3); the band is their weighted 5th–95th percentile.",
           "The 95% band (computed with the frozen wquantile) is identical, so it is not drawn separately. Measurement band, not sampling.",
           "Grey: ±Δ1 = 0.25 pp of GDP, preregistered (prereg. §2, l. 148). Dashed: −1 pp, the size of the 2000–02 fall cited in the",
           "frozen text (l. 284), shown for scale; not a margin. Variants differ by more than 2Δ1 (frozen guard, l. 671).")) +
    theme_paper(mode) + theme(panel.grid.major.y = element_blank())
}

# ---- 2. H2: G = needed cut − room, by tradition and tools -------------------------------------
h2 <- rd("h2.csv")
h2$estimate <- h2$median
h2$y <- factor(h2$model, levels = rev(MODELS))
h2$panel <- factor(sprintf("%s pp of assumed tools; frozen common label: %s", h2$tools, h2$common),
                   levels = unique(sprintf("%s pp of assumed tools; frozen common label: %s", h2$tools, h2$common)))
h2$lab <- sprintf("net-cut exceedance %s · P(room) %s\n%s", num(h2$P_bind), num(h2$P_room), h2$verdict)
h2_fig <- function(mode) {
  ggplot() +
    ail_margin(D2, mode, axis = "x") +
    ail_pointintervals(h2, blue, mode, x = "y", levels = 0.9, horizontal = TRUE) +
    geom_text(data = h2, aes(x = 2.9, y = y, label = lab), hjust = 0, lineheight = 0.9,
              size = 8, size.unit = "pt", family = ail_font(), colour = ink_mix(mode, 0.75)) +
    facet_wrap(~panel, ncol = 1) +
    scale_x_continuous(limits = c(-6.6, 8.6), breaks = seq(-6, 2, 2)) +
    labs(title = "FROZEN RECORD: net-cut exceedance, by modeling tradition",
         x = "G = net cut needed − room (pp of policy rate; > 0: net cut exceeds room, not binding)", y = NULL,
         caption = cap(BAND_NOTE, NO_DRAWS,
                       "Grey: ±Δ2 = 0.5 pp (prereg. §2, l. 149). Net-cut exceedance (frozen name P_bind) = share G > 0; P(room) = share G < −Δ2.",
                       "Right column: the preregistered label per model; strip: the common label (all models must agree).")) +
    theme_paper(mode) + theme(panel.grid.major.y = element_blank())
}

# ---- 2b. corrected room (post-freeze audit): G_gross = gross cut − room ---------------------------
has_corr <- file.exists(file.path(data_dir, "h2_corrected.csv"))
if (has_corr) {
  hc <- rd("h2_corrected.csv")
  hc$estimate <- hc$median
  hc$y <- factor(hc$model, levels = rev(MODELS))
  hc$panel <- factor(sprintf("%s pp of assumed tools", hc$tools), levels = unique(sprintf("%s pp of assumed tools", hc$tools)))
  hc$lab <- sprintf("binds %s · room to spare %s\n%s", num(hc$P_sim), num(hc$P_room), hc$label)
  h2c_fig <- function(mode) {
    ggplot() +
      ail_margin(D2, mode, axis = "x") +
      ail_pointintervals(hc, blue, mode, x = "y", levels = 0.9, horizontal = TRUE) +
      geom_text(data = hc, aes(x = 3.5, y = y, label = lab), hjust = 0, lineheight = 0.9,
                size = 8, size.unit = "pt", family = ail_font(), colour = ink_mix(mode, 0.75)) +
      facet_wrap(~panel, ncol = 1) +
      scale_x_continuous(limits = c(-6.2, 9.4), breaks = seq(-6, 2, 2)) +
      labs(title = "POST-FREEZE (audit): corrected room, gross cut minus room, by model",
           x = "Gross cut needed − room (pp of policy rate; > 0: the rate reaches the floor)", y = NULL,
           caption = cap("Bars: 90% band over 108 cells × 200 draws (equal cell weights), mixing scenario, measurement and parameter variation; dot: median.",
                         "Grey: ±0.5 pp. 'binds' = share of scenarios reaching the floor (equal to gross cut > room, scenario by scenario);",
                         "'room to spare' = share with gross cut at least 0.5 pp below the room. Labels apply the frozen 0.8 convention to the corrected shares.",
                         "Rules: accounting benchmark with no output feedback. NK: bound results outside the model's credible domain.")) +
      theme_paper(mode) + theme(panel.grid.major.y = element_blank())
  }
}

# ---- 3. H3: duration at the bound and cumulative gaps -----------------------------------------
h3 <- rd("h3.csv")
h3$estimate <- h3$median
h3q <- h3[h3$quantity == "dQ", ]
h3q$y <- factor(sprintf("%s\n%s (binding %s)", h3q$model, h3q$verdict, num(h3q$share_binding)),
                levels = rev(sprintf("%s\n%s (binding %s)", h3q$model, h3q$verdict, num(h3q$share_binding))))
h3g <- as_ratio(h3[h3$quantity != "dQ", ])
gname <- c(H3_cum_gap_logratio = "output gap", H3_cum_u_gap_logratio = "unemployment gap")
h3g$y <- factor(sprintf("%s, cumulative %s\n%s", h3g$model, gname[h3g$quantity], h3g$verdict),
                levels = rev(sprintf("%s, cumulative %s\n%s", h3g$model, gname[h3g$quantity], h3g$verdict)))
h3_fig <- function(mode) {
  a <- ggplot() + ail_margin(D3Q, mode, axis = "x") +
    ail_pointintervals(h3q, blue, mode, x = "y", levels = 0.9, horizontal = TRUE) +
    labs(subtitle = sprintf("ΔQ: quarters at the bound vs 2009–15 (28); common label: %s", h3q$common[1]),
         x = "ΔQ (quarters)", y = NULL) +
    theme_paper(mode) + theme(panel.grid.major.y = element_blank())
  b <- ggplot() + ratio_margin(mode) +
    ail_pointintervals(h3g, blue, mode, x = "y", levels = 0.9, horizontal = TRUE) +
    ratio_axis(c(0.02, 0.1, 0.5, 1, 10, 100)) +
    labs(subtitle = "Cumulative gaps vs 2009–15, percent difference (no common label)",
         x = "cumulative gap vs 2009–15 (percent difference; log-ratio axis)", y = NULL) +
    theme_paper(mode) + theme(panel.grid.major.y = element_blank())
  (a / b) + plot_layout(heights = c(3, 4)) + plot_annotation(
    title = "How long the bound would bind, by modeling tradition",
    caption = cap(BAND_NOTE, NO_DRAWS,
                  "Grey: Δ3 = ±4 quarters, or a gap between −20% and +25% of 2009–15 (a ratio in [0.8, 1.25]; prereg. §2, l. 150).",
                  "The NK ΔQ band is dominated by explosive equilibria at the bound (METHODS.md §7; reporting note §6a)."),
    theme = theme_paper(mode))
}

# ---- 4. H4: constraints (FRB/US carries the verdict) ------------------------------------------
h4 <- as_ratio(rd("h4.csv"))
h4$estimate <- h4$median
slab <- c(lr_h4a_1 = "De-anchoring, starting gap 1.0 pp (verdict)", lr_h4a_0 = "De-anchoring, starting gap 0",
          `lr_h4a_0.5` = "De-anchoring, starting gap 0.5 pp",
          lr_h4b_73_half = "Term premium +73 bp, stimulus halved (verdict)",
          lr_h4b_35_full = "Term premium +35 bp, full stimulus",
          lr_h4b_73_withdrawn_after_4 = "Term premium +73 bp, stimulus withdrawn after 4 q")
h4$y <- factor(slab[h4$scenario], levels = rev(slab))
h4_fig <- function(mode) {
  ggplot() +
    ratio_margin(mode) +
    ail_pointintervals(h4[h4$role != "verdict scenario", ], AIL_OKABE_ITO[["skyblue"]], mode,
                       x = "y", levels = 0.9, horizontal = TRUE) +
    ail_pointintervals(h4[h4$role == "verdict scenario", ], blue, mode, x = "y", levels = 0.9,
                       horizontal = TRUE) +
    ratio_axis(c(0.8, 1, 1.25, 1.5, 2, 2.5)) +
    labs(title = "Do de-anchoring and a term premium tighten the constraint? (FRB/US)",
         x = "change in cumulative output loss with the constraint (%; > 0: worse)", y = NULL,
         caption = cap(BAND_NOTE, NO_DRAWS,
                       "Grey: Δ4, a loss ratio of 0.8 to 1.25, −20% to +25% (prereg. §2, l. 151). Dark blue: verdict scenarios (both: constraint worsens);",
                       "light blue: the other preregistered scenarios, reported only. The NK differences carry no verdict and are not drawn.")) +
    theme_paper(mode) + theme(panel.grid.major.y = element_blank())
}

# ---- 5. JST local projection contrast ---------------------------------------------------------
# 100 x log differences shown as percent differences, 100(exp(x/100) - 1) (house rule 2026-11-23)
lp2pct <- function(x) 100 * (exp(x / 100) - 1)
jst <- rd("jst.csv")
for (k in grep("^(estimate|wcr_lower|wcr_upper|lower_|upper_)", names(jst), value = TRUE)) jst[[k]] <- lp2pct(jst[[k]])
ref <- rd("jst_reference.csv")
for (k in c("value", "high", "low")) ref[[k]] <- lp2pct(ref[[k]])
clab <- c(primary = "Primary contrast (β⁵ + γ⁵ Hi) − γ⁵ Lo (the test, h = 5)",
          secondary = "γ Hi − γ Lo (reported, no test)")
jst$panel <- factor(clab[jst$contrast], levels = clab)
jst$x <- jst$h
wcr <- transform(jst, x = h + 0.22)
# v6: JST's published contrasts are interaction (gamma Hi - gamma Lo) contrasts, so they are drawn on that
# panel only (interaction against interaction); the total contrast has no published counterpart
refs <- merge(ref, data.frame(panel = factor(clab[["secondary"]], levels = clab)), by = NULL)
refs$lab <- sprintf("JST %s: %s%%", ifelse(grepl("Table 5", refs$source), "T5", "T6"), num(refs$value))
jst_fig <- function(mode) {
  ggplot() +
    geom_hline(yintercept = 0, colour = ink_mix(mode, 0.5), linewidth = 0.3) +
    geom_segment(data = refs, aes(x = 4.55, xend = 5.45, y = value, yend = value),
                 colour = ail_col(verm, mode), linewidth = ail_lw(0.9), linetype = "22") +
    geom_text(data = refs, aes(x = 5.5, y = value, label = lab), hjust = 0, size = 8, size.unit = "pt",
              family = ail_font(), colour = ail_col(verm, mode)) +
    ail_pointintervals(jst, blue, mode, x = "x") +
    geom_linerange(data = wcr, aes(x = x, ymin = `wcr_lower_0.9`, ymax = `wcr_upper_0.9`),
                   colour = ink_mix(mode, 0.75), linewidth = ail_lw(0.8)) +
    geom_point(data = wcr, aes(x = x, y = estimate), shape = 18, size = 1.4, colour = ink_mix(mode, 0.75)) +
    facet_wrap(~panel, ncol = 2) +
    scale_x_continuous(breaks = 1:5, limits = c(0.7, 6.6)) +
    labs(title = "Equity busts in high- vs low-credit booms (secondary sampling test)",
         x = "Horizon h (years)", y = "Real GDP per capita, percent difference, h years after the peak",
         caption = cap(
           "Blue: 50%, 90%, 95% intervals from the stored SE with t(15), 16 countries (computed, as in reporting note §5; not the frozen method).",
           "Grey, offset: the stored 90% wild-cluster-bootstrap-t interval (frozen method). h = 5: −3.58%, p(WCR) 0.096.",
           "Dashed, right panel only: JST's year-5 γ Hi − γ Lo contrasts, −2.31% (T5) and −1.31% (T6), from their −2.34 and −1.32",
           "(100 × log; prereg. l. 581–583) as 100(exp(b/100) − 1). No margin Δ was preregistered for this contrast;",
           "MDE 4.3%, power 45% at −3.0% (dry run). 16 countries, n 204–234.")) +
    coord_cartesian(clip = "off") +
    theme_paper(mode) + theme(panel.spacing = unit(14, "pt"))
}

# ---- 6. EXPLORATORY: FRB/US fiscal block with the fiscal rule off -----------------------------
ex <- rd("exploratory_frbus_rule_off.csv")
exr <- rd("exploratory_frbus_rule_off_rules_based.csv")
pk <- c(fisc_1 = "Package 1", fisc_2 = "Package 2")
ex$y <- factor(pk[ex$package], levels = rev(pk))
ex_sf <- ex[ex$quantity == "share_filled", ]
ex_mu <- ex[ex$quantity == "multiplier", ]
set_cols <- function(mode) c(`Frozen record (rule on)` = ail_col(verm, mode),
                             `Rule off (exploratory)` = ail_col(blue, mode))
expl_fig <- function(mode) {
  cols <- set_cols(mode)
  dodge <- ifelse(ex_sf$setting == "Frozen record (rule on)", 0.12, -0.12)
  sf <- transform(ex_sf, yy = as.numeric(y) + dodge)
  a <- ggplot(sf) +
    geom_vline(xintercept = c(0, 1), colour = ink_mix(mode, 0.5), linewidth = 0.3,
               linetype = c("solid", "22")) +
    geom_linerange(aes(y = yy, xmin = `lower_0.9`, xmax = `upper_0.9`, colour = setting),
                   linewidth = ail_lw(1.6), na.rm = TRUE) +
    geom_point(aes(value, yy, colour = setting), shape = 21, fill = ail_mode(mode)$paper,
               size = 1.8, stroke = 0.9) +
    scale_colour_manual(values = cols) +
    scale_y_continuous(breaks = seq_along(levels(ex$y)), labels = levels(ex$y),
                       expand = expansion(add = c(0.3, 0.45))) +
    scale_x_continuous(transform = scales::transform_pseudo_log(sigma = 0.2),
                       breaks = c(-0.25, 0, 0.5, 1, 2, 5, 10, 20),
                       labels = c("−0.25", "0", "0.5", "1", "2", "5", "10", "20")) +
    geom_text(aes(value, yy, colour = setting, label = ifelse(grepl("Frozen", setting), "frozen", "rule off")),
              vjust = -1, size = 8, size.unit = "pt", family = ail_font()) +
    labs(subtitle = "Share of the bound's output cost filled",
         x = "share filled (pseudo-log scale; 1 = fully filled)", y = NULL) +
    coord_cartesian(clip = "off") +
    theme_paper(mode) + theme(panel.grid.major.y = element_blank())
  ends <- exr[exr$multiplier == max(exr$multiplier), ]
  ends$colour <- cols[ends$setting]
  ends$label <- ifelse(grepl("Frozen", ends$setting), "frozen (rule on)", "rule off")
  b <- ggplot(exr, aes(multiplier, stimulus_needed_pp, colour = setting)) +
    geom_line(linewidth = ail_lw(0.9)) + geom_point(size = 1.4) +
    scale_colour_manual(values = cols) +
    geom_text(data = ends, aes(x = multiplier + 0.1, y = stimulus_needed_pp, label = label,
                               vjust = ifelse(grepl("Frozen", setting), -0.1, 1.1)),
              hjust = 0, size = 8, size.unit = "pt", family = ail_font()) +
    coord_cartesian(clip = "off") +
    scale_x_continuous(breaks = unique(exr$multiplier)) +
    labs(subtitle = "Rules-based stimulus needed",
         x = "assumed multiplier", y = "pp of GDP") +
    theme_paper(mode) + theme(plot.margin = margin(6, 60, 6, 6))
  (a | b) + plot_layout(widths = c(1.15, 1)) + plot_annotation(
    title = "EXPLORATORY: FRB/US fiscal block with the fiscal rule switched off",
    subtitle = "Not preregistered; replaces no frozen result (author decision 2026-10-26; diagnosis §2.1)",
    caption = cap(
      "Vermillion: frozen record (dfpsrp = 1), median only (no band stored). Blue: rule off (dfpdbt = dfpsrp = 0), median and",
      "unweighted 5th–95th percentile over the 6,075 pairs where the bound costs output (21,600 pairs = 108 cells × 200 draws).",
      "Every other setting as frozen. No margin applies: the fiscal blocks are reported only, with no verdict.",
      "Source: analysis/exploratory/frbus_fiscal_rule_off.yaml."),
    theme = theme_paper(mode))
}

# ---- 7. plain-language version: the investment shock, one comparison --------------------------
# v6: two numbers on one scale, observed 2000-02 fall vs the
# hypothetical proportional reversal of the measured boom (input-output measure); the trade-code checks
# move to the methods note. Data: popsci_shock_v6.csv (v6_text.py, from findings.yaml H1 io row).
popsci_shock_fig <- function(mode) {
  pv <- rd("popsci_shock_v6.csv")
  pv$y <- factor(pv$label, levels = rev(pv$label))
  kc <- c(observed = ink_mix(mode, 0.55), hypothetical = ail_col(blue, mode))
  ggplot(pv) +
    geom_col(aes(value, y, fill = kind), width = 0.55) +
    scale_fill_manual(values = kc, guide = "none") +
    geom_text(aes(value, y, label = sprintf("%s points of GDP", num(value))), hjust = -0.08, size = 9,
              size.unit = "pt", family = ail_font(), colour = ink_mix(mode, 0.85)) +
    scale_x_continuous(limits = c(0, 1.35), breaks = seq(0, 1, 0.25), expand = c(0, 0)) +
    labs(title = "Reversing the AI-related investment boom so far: about half the 2000–02 fall",
         x = "Fall in direct investment, percentage points of GDP", y = NULL,
         caption = cap("Main measure: US-made information-processing equipment plus software, as a share of GDP.",
                       "Imported equipment is removed, software is assumed to be made in the US, and construction is left out.",
                       "Hypothetical: the 0.44-point rise of 2022–2026 reversed in the same proportion as the 1990s boom.")) +
    theme_paper(mode) + theme(panel.grid.major.y = element_blank())
}

# ---- 8. post-freeze audit (deviation 1): tools curve, technical and plain-language ---------------
has_audit <- file.exists(file.path(data_dir, "audit_tools.csv"))
if (has_audit) {
  at <- rd("audit_tools.csv")
  at$model <- factor(at$model, levels = MODELS)
  oi <- unname(AIL_OKABE_ITO[c("blue", "vermillion", "green")])
  tools_fig <- function(mode, plain = FALSE) {
    cols <- vapply(oi, function(k) ail_col(k, mode), "")
    names(cols) <- MODELS
    d <- at
    if (plain) {
      pl <- c(Rules = "Simple policy rule", NK = "Textbook model", `FRB/US` = "FRB/US")
      names(cols) <- pl[names(cols)]
      d$model <- factor(pl[as.character(d$model)], levels = pl)
    }
    if (plain) {
      # v6: FRB/US in the foreground; the other two approaches in grey; the study's yardstick (at least
      # half a point of room left) as a separate FRB/US line with a labelled point at 1 pp of tools
      fr <- d[d$model == "FRB/US", ]
      oth <- d[d$model != "FRB/US", ]
      p1 <- fr[fr$tools_pp == 1, ]
      return(ggplot() +
        geom_line(data = oth, aes(tools_pp, gross_exceedance_share, group = model), colour = ink_mix(mode, 0.35),
                  linewidth = 0.5) +
        geom_line(data = fr, aes(tools_pp, gross_exceedance_share), colour = ail_col(blue, mode), linewidth = 1.0) +
        geom_line(data = fr, aes(tools_pp, room_suffices_share), colour = ail_col(blue, mode), linewidth = 0.8,
                  linetype = "42") +
        geom_hline(yintercept = 0.8, colour = ink_mix(mode, 0.45), linewidth = 0.3, linetype = "22") +
        geom_point(data = p1, aes(tools_pp, room_suffices_share), colour = ail_col(verm, mode), size = 2.6) +
        annotate("text", x = 1.08, y = 0.72, hjust = 0, vjust = 1, lineheight = 1.05, size = 8, size.unit = "pt",
                 family = ail_font(), colour = ail_col(verm, mode),
                 label = "At 1 point of extra stimulus, 80 in 100 FRB/US\ncombinations keep at least half a point\nof room: the study's yardstick") +
        annotate("text", x = 1.45, y = 0.99, hjust = 0, vjust = 1, size = 8, size.unit = "pt", family = ail_font(),
                 colour = ail_col(blue, mode), label = "FRB/US: at least half a point of room left (dashed)") +
        annotate("text", x = 0.05, y = 0.33, hjust = 0, vjust = 0, size = 8, size.unit = "pt", family = ail_font(),
                 colour = ail_col(blue, mode),
                 label = "FRB/US: needs more stimulus than all the assumed tools provide (solid)") +
        scale_x_continuous(breaks = 0:3, limits = c(0, 3)) +
        scale_y_continuous(labels = function(x) paste0(round(100 * x), "%"), limits = c(0, 1),
                           breaks = seq(0, 1, 0.2)) +
        labs(title = "How often the Fed runs short, by how well its other tools work (FRB/US)",
             x = "Assumed stimulus from bond buying and guidance (percentage points of rate cuts)",
             y = "Share of tested combinations",
             caption = cap("21,600 simulated combinations (108 equally weighted stress scenarios, each run 200 ways); not probabilities.",
                           "Solid and dashed lines are different outcomes, so one is not 100% minus the other. Grey: a simple",
                           "policy rule and a textbook model, solid outcome only. Easing that was already expected is counted.")) +
        theme_paper(mode))
    }
    ann <- list()
    ggplot(d, aes(tools_pp, gross_exceedance_share, colour = model)) +
      ann +
      geom_line(linewidth = 0.8) + geom_point(size = 1.6) +
      scale_colour_manual(values = cols, name = NULL) +
      scale_x_continuous(breaks = 0:3, limits = c(0, 3)) +
      scale_y_continuous(labels = function(x) paste0(round(100 * x), "%"), limits = c(0, NA)) +
      labs(title = if (plain) "How often the Fed's room falls short, by how well its other tools work"
                   else "POST-FREEZE (deviation 1): gross cut above the room, by assumed tool effectiveness",
           x = if (plain) "Assumed stimulus from bond buying and guidance (percentage points of rate cuts)"
               else "Assumed effectiveness of new tools (pp of equivalent rate cuts)",
           y = if (plain) "Share of simulated combinations" else "Share of scenarios, gross cut > room",
           caption = if (plain) cap("108 equally weighted stress scenarios, each run 200 ways; not probabilities.",
                                     "Some easing was already expected. The calculation counts that easing when it measures",
                                     "how much room the Fed uses.")
                     else cap("Gross cut C_gross = i0 − min unconstrained rate, against room 3.75 pp + tools; equal cell weights,",
                              "21,600 scenarios per approach. Unconstrained-path measure: no model is re-solved at intermediate values.",
                              "The NK model's bound results are outside its credible domain; the rules have no output feedback.")) +
      theme_paper(mode) + theme(legend.position = "top", legend.justification = "left")
  }
}

figs <- list(
  h1_shock = list(h1_fig, 4.6),
  h2_room = list(h2_fig, 3.8),
  h3_duration = list(h3_fig, 5.0),
  h4_constraints = list(h4_fig, 3.6),
  jst_contrast = list(jst_fig, 4.2),
  exploratory_frbus_fiscal_rule_off = list(expl_fig, 3.8)
)
# the plain-language shock figure needs v6_text.py's CSV (not written by make_inputs.py)
if (file.exists(file.path(data_dir, "popsci_shock_v6.csv")))
  figs <- c(list(popsci_shock = list(popsci_shock_fig, 3.2)), figs)
if (has_corr) figs$h2_corrected <- list(h2c_fig, 3.8)
if (file.exists(file.path(data_dir, "survival.csv"))) {
  sv <- rd("survival.csv")
  surv_fig <- function(mode) {
    cols <- c(output = ail_col(AIL_OKABE_ITO[["blue"]], mode), unemployment = ail_col(AIL_OKABE_ITO[["vermillion"]], mode))
    ggplot(sv, aes(quarter, unrecovered, colour = series)) +
      geom_step(linewidth = 0.8) +
      scale_colour_manual(values = cols, name = NULL) +
      scale_y_continuous(labels = function(x) paste0(round(100 * x), "%"), limits = c(0, 1)) +
      scale_x_continuous(breaks = seq(0, 60, 10)) +
      labs(title = "POST-FREEZE: binding FRB/US scenarios not yet recovered, by quarter",
           x = "Quarters after the bust", y = "Share not yet recovered",
           caption = cap("Output: gap within 0.5 pp of the no-shock path from that quarter on; unemployment: within 0.25 pp.",
                         "5,790 binding scenarios, equal cell weights. Equity drawdown and spread are held by design; censored at 60.")) +
      theme_paper(mode) + theme(legend.position = "top", legend.justification = "left")
  }
  figs$v3_survival <- list(surv_fig, 3.4)
}
if (file.exists(file.path(data_dir, "v5_path.csv"))) {
  vp <- rd("v5_path.csv")
  lv <- c("No lower bound", "Lower bound (constrained)", "Historical term alone: fitted response", "Historical term: annual target")
  g1 <- rbind(data.frame(quarter = vp$quarter, value = vp$nobound_gap, series = lv[1]),
              data.frame(quarter = vp$quarter, value = vp$bound_gap, series = lv[2]),
              data.frame(quarter = vp$quarter, value = vp$historical_fit, series = lv[3]),
              data.frame(quarter = vp$quarter, value = vp$historical_target, series = lv[4]))
  g1$panel <- "Output gap relative to the no-shock path (pp)"
  g2 <- rbind(data.frame(quarter = vp$quarter, value = vp$nobound_i, series = lv[1]),
              data.frame(quarter = vp$quarter, value = vp$bound_i, series = lv[2]))
  g2$panel <- "Policy rate (%)"
  gg <- rbind(g1, g2); gg$series <- factor(gg$series, levels = lv)
  gg$panel <- factor(gg$panel, levels = c("Output gap relative to the no-shock path (pp)", "Policy rate (%)"))
  path_fig <- function(mode) {
    cols <- c(ail_col(AIL_OKABE_ITO[["blue"]], mode), ail_col(AIL_OKABE_ITO[["vermillion"]], mode),
              ail_col(AIL_OKABE_ITO[["green"]], mode), ink_mix(mode, 0.55))
    names(cols) <- lv
    ggplot(gg[is.finite(gg$value), ], aes(quarter, value, colour = series)) +
      geom_vline(xintercept = 19.5, colour = ink_mix(mode, 0.5), linewidth = 0.3, linetype = "22") +
      geom_hline(data = data.frame(panel = factor("Policy rate (%)", levels = levels(gg$panel)), y = 0.125),
                 aes(yintercept = y), colour = ink_mix(mode, 0.5), linewidth = 0.3) +
      geom_line(data = function(x) x[x$series != lv[4], ], linewidth = 0.7) +
      geom_step(data = function(x) x[x$series == lv[4], ], linewidth = 0.7, linetype = "42") +
      facet_wrap(~panel, ncol = 2, scales = "free_y") +
      scale_colour_manual(values = cols, name = NULL) +
      scale_x_continuous(breaks = seq(0, 60, 10)) +
      labs(title = "POST-FREEZE: one high-stress FRB/US scenario (stored audit paths)",
           x = "Quarters after the bust", y = NULL,
           caption = cap("Cell: full reversal (R = 1) over 4 quarters, d2000 drawdown, full historical weight (w = 1); draw 67 (input-output measure),",
                         "the median-recovery binding draw of the cell. Dashed line: end of year 5 (quarter 20), where the historical add-factor stops.",
                         "Fitted response: full no-bound run minus the same run without the historical term. Floor at 0.125%.")) +
      theme_paper(mode) + theme(legend.position = "top", legend.justification = "left") +
      guides(colour = guide_legend(nrow = 2))
  }
  figs$v5_path <- list(path_fig, 3.8)
}
if (has_audit) {
  figs$audit_tools <- list(function(mode) tools_fig(mode), 3.6)
  figs$popsci_room <- list(function(mode) tools_fig(mode, plain = TRUE), 3.4)
}
for (nm in names(figs)) {
  s <- ail_save(figs[[nm]][[1]], nm, out, height = figs[[nm]][[2]])
  cat(sprintf("%-40s %-6s pdf %5.0f KB  max marks %d\n", nm, s$path, s$final_pdf_bytes / 1024,
              max(unlist(s$marks_per_layer))))
}
