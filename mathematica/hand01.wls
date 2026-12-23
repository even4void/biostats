#!/usr/bin/env -S wolframscript --print all
(* ::Package:: *)

(* REPL only *)
SetDirectory["~/cwd/biostats/mathematica"]

con = OpenWrite["hand01.log"];
AppendTo[$Output, con];

(* Polymorphism data *)

d = Import["../data/polymorphism.dta", "Dataset"];

ds = Flatten /@ List @@@ Normal @ d;
lbls = <|1 -> "1.6/1.6", 2 -> "1.6/0.7", 3 -> "0.7/0.7"|>;
d = d[All, {"genotype" -> (lbls[Round[#]] &)}]

grouped = GroupBy[Normal[d], #genotype &];

s = Dataset@KeyValueMap[
  <|
    "Genotype" -> #1,
    "N" -> Length[#2],
    "Mean" -> N@Mean[#2[[All, "age"]]],
    "SD" -> N@StandardDeviation[#2[[All, "age"]]]
  |> &,
 grouped
];

Print[s]

genotypes = Sort[Keys[grouped]];
ymax = Max[Table[HistogramList[grouped[g][[All, "age"]], {5}][[2]],
  {g, genotypes}]];

fig01 = GraphicsGrid[{Table[Histogram[grouped[g][[All, "age"]], {5},
  PlotLabel -> Style[Lookup[lbls, Round[g], g], Bold, 11],
  FrameLabel -> {"Age at diagnosis", If[g === First[genotypes], "Count", None]},
  ChartStyle -> Directive[RGBColor[0.27, 0.51, 0.71],
    EdgeForm[RGBColor[0.21, 0.39, 0.55]]],
  PlotRange -> {{Automatic, Automatic}, {0, ymax}}],
  {g, genotypes}]}];

Export["figs/fig-01-01.pdf", fig01];

m = LinearModelFit[d[[All, {3, 2}]], x, x, NominalVariables -> x];
Print[m["ANOVATable"]]

ErrorMarginNormal[x_, p_] := Quantile[NormalDistribution[0, 1], 1 - p/2] *
  StandardDeviation[x]/Sqrt[Length[x]]
MeanCINormal[x_] := Around[Mean[x], ErrorMarginNormal[x, .05]]

cis = Table[{x[[1, 3]], MeanCINormal[x[[All, 2]]]}, {x, GatherBy[ds, #[[3]]&]}];

ddn = MapAt[# + RandomReal[{-.05,.05}]&, ds, {All, 3}];  (* jittering on x-axis *)

fig02 = Show[ListPlot[ddn[[All, {3, 2}]],
  PlotStyle -> Directive[Opacity[0.35], PointSize[Medium], GrayLevel[0.5]]],
  ListPlot[cis, PlotStyle -> Directive[Black]], AxesOrigin -> {0.5, 30},
  Frame -> True, FrameLabel -> {"Genotype", "Age"},
  FrameTicks -> {{Automatic, None}, {KeyValueMap[List, lbls], None}},
  PlotRange -> {{0.5, 3.5}, Automatic}];

Export["figs/fig-01-02.pdf", fig02];

pairs = Subsets[genotypes, {2}];
n = Length[d];
k = Length[genotypes];
df = n - k;
se = Sqrt[Total[(Length[grouped[#]] - 1)*Variance[grouped[#][[All, "age"]]] & /@
  genotypes] / df];

pooled = Dataset[Table[With[{g1 = p[[1]], g2 = p[[2]],
  v1 = grouped[p[[1]]][[All, "age"]], v2 = grouped[p[[2]]][[All, "age"]]},
  With[{tStat = (Mean[v1] - Mean[v2]) / (se * Sqrt[1/Length[v1] + 1/Length[v2]])},
    <|"Contrast" -> g1 <> " vs " <> g2, "t-stat" -> Abs[tStat],
      "p-value" -> 2*SurvivalFunction[StudentTDistribution[df], Abs[tStat]]|>]],
  {p, pairs}]];

groups = Normal[d[GroupBy["genotype"], All, "age"]];

nonpooled = Dataset[Subsets[Normal[groups], {2}] /. {(g1_ -> v1_), (g2_ -> v2_)} :>
    With[{res = TTest[{v1, v2}, Automatic, {"TestStatistic", "PValue"},
            VerifyTestAssumptions -> {"EqualVariance" -> False}]},
      <|
        "Pair" -> ToString[g1] <> " vs " <> ToString[g2],
        "t-stat" -> res[[1]],
        "p-value" -> res[[2]]
      |>
    ]]

Print[pooled]
Print[nonpooled]

geno2 = DeleteCases[genotypes, "0.7/0.7"];
twogrp = TTest[{grouped[geno2[[2]]][[All, "age"]],
  grouped[geno2[[1]]][[All, "age"]]},
  Automatic, "HypothesisTestData"];

Print[ToString[twogrp["TestDataTable"], OutputForm]]

(* ToothGrowth dataset *)

d = Import["../data/toothgrowth.dta", "Dataset"];
ds = Flatten /@ List @@@ Normal @ d;

avg = Table[{x[[1, 3]], Mean[x[[All, 1]]]}, {x, GatherBy[ds, #[[{2, 3}]]&]}];

ddn = MapAt[# + RandomReal[{-.05,.05}]&, ds, {All, 3}];
ddn = SplitBy[ddn, #[[2]]&];

fig06 = Show[ListPlot[ddn[[All, All, {3, 1}]], AxesLabel -> {Dose, Length},
  PlotRange -> {{0.25, 2.25}, Automatic}, GridLines -> Automatic],
  ListPlot[Take[avg, 3], Joined -> True, PlotStyle -> ColorData[97][1]],
  ListPlot[Take[avg, -3], Joined -> True, PlotStyle -> ColorData[97][2]]];

Export["figs/fig-01-06.pdf", fig06];

Close[con];
