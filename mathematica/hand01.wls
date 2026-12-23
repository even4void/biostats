#!/usr/bin/env -S wolframscript --print all
(* ::Package:: *)

baseStyle = {
  FontFamily -> "Helvetica",
  FontSize -> 11,
  Frame -> True,
  FrameStyle -> Directive[GrayLevel[0.8]],
  GridLines -> Automatic,
  GridLinesStyle -> Directive[GrayLevel[0.92]],
  ImageSize -> {8*72, 6*72}
};

(* REPL only *)
SetDirectory["~/cwd/biostats/mathematica"]

con = OpenWrite["hand01.log"];
AppendTo[$Output, con];

(* Polymorphism data *)

d = Import["../data/polymorphism.dta", "Dataset"];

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

lbls = <|1 -> "1.6/1.6", 2 -> "1.6/0.7", 3 -> "0.7/0.7"|>;
genotypes = Sort[Keys[grouped]];
ymax = Max[Table[HistogramList[grouped[g][[All, "age"]], {5}][[2]], {g, genotypes}]];

fig01 =
  GraphicsGrid[
    {Table[
      Histogram[grouped[g][[All, "age"]], {5},
        PlotLabel -> Style[Lookup[lbls, Round[g], g], Bold, 11],
        FrameLabel -> {"Age at diagnosis", If[g === First[genotypes], "Count", None]},
        ChartStyle -> Directive[RGBColor[0.27, 0.51, 0.71], EdgeForm[RGBColor[0.21, 0.39, 0.55]]],
        PlotRange -> {{Automatic, Automatic}, {0, ymax}},
        Evaluate@FilterRules[baseStyle, Options[Histogram]]
      ],
      {g, genotypes}
    ]}
  ];
Export["figs/fig-01-01.pdf", fig1];

m = LinearModelFit[d[[All, {3, 2}]], x, x, NominalVariables -> x];
m["ANOVATable"]

(* Needs["HypothesisTesting`"] *)
(* cis = Table[{x[[1, 3]], MeanCI[x[[All, -2]]]}, {x, GatherBy[ds, #[[3]]&]}] *)

ds = Flatten /@ List @@@ Normal @ d;

ErrorMarginNormal[x_, p_] := Quantile[NormalDistribution[0, 1], 1 - p/2] * StandardDeviation[x]/Sqrt[Length[x]]
MeanCINormal[x_] := Around[Mean[x], ErrorMarginNormal[x, .05]]
cis = Table[{x[[1, 3]], MeanCINormal[x[[All, 2]]]}, {x, GatherBy[ds, #[[3]]&]}];

ddn = MapAt[# + RandomReal[{-.05,.05}]&, ds, {All, 3}];  (* jittering on x-axis *)
xlabs = {{1, "1.6/1.6"}, {2, "1.6/0.7"}, {3, "0.7/0.7"}};
g = Show[ListPlot[ddn[[All, {3, 2}]], Ticks -> {xlabs, Automatic},
  AxesLabel -> {Genotype, Age}, PlotRange -> {{0.5, 3.5}, Automatic}],
  ListPlot[cis]];
Export["figs/fig-01-02.pdf", g];

(* ToothGrowth dataset *)

d = Import["../data/toothgrowth.dta", "Dataset"];
ds = Flatten /@ List @@@ Normal @ d;

avg = Table[{x[[1, 3]], Mean[x[[All, 1]]]}, {x, GatherBy[ds, #[[{2, 3}]]&]}];

ddn = MapAt[# + RandomReal[{-.05,.05}]&, ds, {All, 3}];
ddn = SplitBy[ddn, #[[2]]&];

g = Show[ListPlot[ddn[[All, All, {3, 1}]], AxesLabel -> {Dose, Length},
  PlotRange -> {{0.25, 2.25}, Automatic}, GridLines -> Automatic],
  ListPlot[Take[avg, 3], Joined -> True, PlotStyle -> ColorData[97][1]],
  ListPlot[Take[avg, -3], Joined -> True, PlotStyle -> ColorData[97][2]]];
Export["figs/fig-01-06.pdf", g];

Close[con];
