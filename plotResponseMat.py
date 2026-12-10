#!/usr/bin/env python3
import ROOT
import argparse
import json
import os
import sys
from Utilities.scripts import makeSimpleHtml
import Utilities.helper_functions as helper
import configparser

with open("Templates/config.%s" % os.getlogin()) as fconfig:
    config = configparser.ConfigParser()
    config.read_file(fconfig)
    sys.path.insert(0, config["Setup"]["scriptPath"].replace("$CMSSW_BASE", os.environ["CMSSW_BASE"]))
import ConfigureJobs


def evaluateNested(func, iterable, start=None):
    it = iter(iterable)
    if start is None:
        try:
            start = next(it)
        except StopIteration as err:
            raise TypeError("reduce() of empty sequence with no initial value") from err
    accum_value = start
    for x in iterable:
        split = str(x).strip(")").split("(")
        function_call = split[0]
        accum_value = func(accum_value, function_call)
        if len(split) != 1:
            if len(split[1]) == 0:
                accum_value = accum_value()
            else:
                func_args = split[1].split(",")
                accum_value = accum_value(*func_args)
    return accum_value


def setAttributes(tObject, attributes):
    for function_call, params in attributes.items():
        if not isinstance(params, list):
            params = [params]
        parsed_params = []
        for param in params:
            param_str = str(param)
            if "ROOT" in param_str:
                expr = param_str.replace("ROOT.", "")
                if "+" in param_str:
                    values = [x.strip() for x in expr.split("+")]
                    root_val = evaluateNested(getattr, values[0].split("."), ROOT)
                    root_val += int(values[1])
                elif "-" in param_str:
                    values = [x.strip() for x in expr.split("-")]
                    root_val = evaluateNested(getattr, values[0].split("."), ROOT)
                    root_val -= int(values[1])
                else:
                    root_val = evaluateNested(getattr, expr, ROOT)
                param = root_val
            parsed_params.append(param)
        evaluateNested(getattr, function_call.split("."), tObject)(*parsed_params)


def getTextBox(text):
    text_box = ROOT.TPaveText(0.2, 0.88, 0.4 + 0.02 * len(text), 0.81, "blNDC")
    ROOT.SetOwnership(text_box, False)
    text_box.SetFillColor(0)
    text_box.SetLineColor(ROOT.kBlack)
    text_box.SetBorderSize(1)
    text_box.SetTextFont(42)
    text_box.AddText(text)


def makePlots(infile, signal, varname, channel=None, attributes=None):
    respname = f"{varname}_ResponseMatrix"
    if channel is not None:
        respname += f"_{channel}"
    resp = infile.Get(f"{signal}/{respname}")
    resp.SetTitle("")
    if attributes is not None:
        setAttributes(resp, attributes)
    resp.Draw("COLZ TEXT")


def makeNormPlots(infile, signal, varname, channel=None, gennorm=False, reconorm=False, attributes=None):
    respname = f"{varname}_ResponseMatrix"
    if channel is not None:
        respname += f"_{channel}"

    genname = f"Gen{varname}"
    if channel is not None:
        genname += f"_{channel}Gen"

    reconame = varname
    if channel is not None:
        reconame += f"_{channel}"

    resp = infile.Get(f"{signal}/{respname}")
    gen = infile.Get(f"{signal}/{genname}")
    reco = infile.Get(f"{signal}/{reconame}")

    normname = f"{respname}" + ("_gennorm" if gennorm else "_norm")
    normname = respname
    if gennorm:
        normname += "_gennorm"
    elif reconorm:
        normname += "_reconorm"
    else:
        normname += "_norm"

    try:
        normresp = resp.Clone(normname)
    except ReferenceError as err:
        raise ValueError(f"{respname} not found in {infile.GetName()}") from err

    ROOT.SetOwnership(normresp, False)
    normresp.SetTitle("")

    if not gennorm and not reconorm:
        normresp.GetZaxis().SetRangeUser(0, 1)

    nbinsx = resp.GetNbinsX()
    nbinsy = resp.GetNbinsY()
    assert nbinsx == reco.GetNbinsX(), (
        f"The reco histogram binning does not match the x-axis of the 2D response matrix for {respname}"
    )
    assert nbinsy == gen.GetNbinsX(), (
        f"The gen histogram binning does not match the y-axis of the 2D response matrix for {respname}"
    )
    tot_resp = 0
    tot_gen = 0
    tot_reco = 0
    if reconorm:
        for xbin in range(1, nbinsx + 1):
            recoval = reco.GetBinContent(xbin)
            tot_reco += recoval
            for ybin in range(1, nbinsy + 1):
                gbin = resp.GetBin(xbin, ybin)
                respval = resp.GetBinContent(gbin)
                tot_resp += respval

                normresp.SetBinContent(gbin, respval / recoval if recoval > 0 else 0)
    else:
        for ybin in range(1, nbinsy + 1):
            genval = gen.GetBinContent(ybin)
            tot_gen += genval

            gensum = 0
            if not gennorm:
                for xbin in range(1, nbinsx + 1):
                    gensum += resp.GetBinContent(resp.GetBin(xbin, ybin))

            for xbin in range(1, nbinsx + 1):
                gbin = resp.GetBin(xbin, ybin)
                respval = resp.GetBinContent(gbin)
                tot_resp += respval

                if gennorm:
                    respval = respval / genval if genval > 0 else 0
                else:
                    respval = respval / gensum if gensum > 0 else 0
                normresp.SetBinContent(gbin, respval)
            # print(genval, gensum)

    if attributes is not None:
        setAttributes(normresp, attributes)
    normresp.Draw("COLZ TEXT")

    # text_box = getTextBox(signal)
    # text_box.Draw()

    with open("temp.txt", "w") as tempfile:
        tempfile.write(f"===== {varname} =====\n\n")
        if gennorm:
            tempfile.write(f"Total gen events: {tot_gen:.2f}\n")
            tempfile.write(f"Total gen-reco events: {tot_resp:.2f}\n")
            tempfile.write(f"Efficiency: {tot_resp / (tot_gen + tot_resp) * 100:.2f}%\n")
        elif reconorm:
            tempfile.write(f"Total reco events: {tot_reco:.2f}\n")
            tempfile.write(f"Total gen-reco events: {tot_resp:.2f}\n")
            tempfile.write(f"Volunteers: {tot_reco - tot_resp:.2f}\n")
            tempfile.write(f"Percent volunteers: {(tot_reco - tot_resp) / tot_reco * 100:.2f}%\n")
        else:
            tempfile.write(f"Total gen-reco events: {tot_resp:.2f}\n")


def main():
    SIGNAL_GROUPS = ["qqZZ-powheg", "ggZZ", "qqZZjj-ewk"]

    parser = argparse.ArgumentParser()
    parser.add_argument("-l", "--luminosity", type=float, help="Luminosity in fb-1.")
    parser.add_argument("-a", "--analysis", required=True, help="name of analysis (e.g. ZZ4l2022)")
    parser.add_argument("-y", "--year", type=str, help="year for analysis")
    parser.add_argument("--thesis", action="store_true", help="Write 'Thesis' in CMS style text")
    parser.add_argument("--preliminary", action="store_true", help="Write 'Preliminary' in CMS style text")
    parser.add_argument("--simulation", action="store_true", help="Write 'Simulation' in CMS style text")
    parser.add_argument(
        "--selection",
        default="ResponseMatrices",
        help="Selection name to save plots in (default is 'ResponseMatrices')",
    )
    parser.add_argument(
        "-s",
        "--signal_groups",
        type=lambda val: val.strip().split(","),
        default=SIGNAL_GROUPS,
        help="ZZ signal groups to plot response matrices",
    )
    parser.add_argument("-c", "--channel", help="Channel to plot (default: inclusive)")
    parser.add_argument(
        "-b",
        "--branches",
        type=lambda val: val.strip().split(","),
        default=["Mass"],
        help="List (separate by commas) of names of branches with response matrices to plot",
    )
    parser.add_argument(
        "infile", help="input Combine histogram file (from setupZZCombineRun3.py) with response matrices"
    )
    args = parser.parse_args()

    if args.luminosity is None and args.year is not None:
        args.luminosity = ConfigureJobs.getLuminosity(args.year)

    lumi_text = []
    if args.thesis:
        lumi_text.append("Thesis")
    elif args.preliminary:
        lumi_text.append("Preliminary")
    if args.simulation:
        lumi_text.append("Simulation")

    # For compatibility with helper.savePlot
    args.output_file = ""
    args.no_html = False

    config_name = "Templates/config.%s" % os.getlogin()
    if not os.path.isfile(config_name):
        parser.error("Failed to find valid config file. Looking for %s" % config_name)
    config = configparser.ConfigParser()
    with open(config_name) as fconfig:
        config.read_file(fconfig)
    if "gituser" not in config["Setup"]:
        parser.error("gituser not specified in config file %s" % config_name)
    ROOT.dotrootImport("%s/CMSPlotDecorations" % config["Setup"]["gituser"])

    ROOT.gROOT.SetBatch(True)
    ROOT.gStyle.SetOptStat(0)
    ROOT.gStyle.SetLegendBorderSize(0)
    ROOT.gStyle.SetPaintTextFormat(".2f")
    canvas = ROOT.TCanvas("canvas", "canvas")

    plot_objects = {}
    with open(
        os.path.join(
            ConfigureJobs.getManagerPath(),
            ConfigureJobs.getManagerName(),
            "PlotObjects",
            args.analysis,
            "LooseLeptons.json",
        )
    ) as infile:
        plot_objects = json.load(infile)

    with ROOT.TFile.Open(args.infile) as infile:
        for signal in args.signal_groups:
            folder_name = signal + (f"/{args.channel}" if args.channel is not None else "")
            plot_path, html_path = helper.getPlotPaths(f"{args.analysis}/{args.selection}", folder_name, True)
            for branch in args.branches:
                # Plot non-normalized response matrix
                respname = f"{branch}_ResponseMatrix"
                attributes = plot_objects[respname]["Attributes"] if respname in plot_objects else None
                plot_name = respname

                makePlots(infile, signal, branch, channel=args.channel, attributes=attributes)
                ROOT.CMSlumi(canvas, 0, 0, f"{args.luminosity:.1f} fb^{{-1}} (13.6 TeV)", " ".join(lumi_text))

                helper.savePlot(canvas, plot_path, html_path, plot_name, False, args)
                makeSimpleHtml.writeHTML(html_path.replace("/plot", ""), "Response Matrices", latest=plot_name)

                # Plot normalized response matrices by
                #  - Normalizing each row to 1
                #  - Normalizing each row by corresponding gen bin
                #  - Normalizing each column by corresponding reco bin
                configmap = {
                    "norm": {"gennorm": False, "reconorm": False},
                    "gennorm": {"gennorm": True, "reconorm": False},
                    "reconorm": {"gennorm": False, "reconorm": True},
                }
                for key, info in configmap.items():
                    plot_name = respname + f"_{key}"

                    makeNormPlots(infile, signal, branch, channel=args.channel, attributes=attributes, **info)
                    ROOT.CMSlumi(canvas, 0, 0, f"{args.luminosity:.1f} fb^{{-1}} (13.6 TeV)", " ".join(lumi_text))

                    helper.savePlot(canvas, plot_path, html_path, plot_name, True, args)
                    makeSimpleHtml.writeHTML(html_path.replace("/plot", ""), "Response Matrices", latest=plot_name)

    canvas.Close()


if __name__ == "__main__":
    main()
