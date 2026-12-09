import ROOT
ROOT.gROOT.SetBatch(True)

import argparse
import sys, os
import json

import cmsstyle as cms
cms.setCMSStyle()
cms.SetExtraText("Simulation Preliminary")
cms.SetLumi("")
cms.SetEnergy(13)
cms.ResetAdditionalInfo()
style = cms.getCMSStyle()
style.SetTitleSize(0.05, "X")
style.SetTitleOffset(1.5, "Y")

palette = [
    ROOT.TColor.GetColor("#5790fc"),
    ROOT.TColor.GetColor("#f89c20"),
    ROOT.TColor.GetColor("#e42536"),
    ROOT.TColor.GetColor("#964a8b"),
    ROOT.TColor.GetColor("#9c9ca1"),
]


def get_arguments() :
    argparser = argparse.ArgumentParser(description='Plot the efficiency of Bs-Jet matching')
    argparser.add_argument('--config', type=str,
                           required=True,
                           help='Configuration file')
    return argparser.parse_args()

def norm_hist(histo, target_norm = 1.):

    for i in range(1, histo.GetNbinsX()+1):
        yi = histo.GetBinContent(i)/histo.GetBinWidth(i)
        histo.SetBinContent(i, yi)
    histo.Scale(target_norm/histo.Integral())
    return histo

def style_efficiency(graph, color=ROOT.kBlue, marker=20):
    graph.SetLineColor(color)
    graph.SetMarkerColor(color)
    graph.SetMarkerStyle(marker)
    graph.SetMarkerSize(1.2)
    graph.SetLineWidth(2)

def plot_2d_efficiency(infile, num_name, den_name, outname, outdir):
    f = ROOT.TFile(infile)
    h_num = f.Get(num_name)
    h_den = f.Get(den_name)

    eff2d = ROOT.TEfficiency(h_num, h_den)
    eff2d.SetName(f"eff2d_{num_name}")
    eff2d.Draw("COLZ")
    ROOT.gPad.Update()
    h_painted = eff2d.GetPaintedHistogram()
    h_painted.SetTitle("")
    h_painted.GetXaxis().SetTitle("p_{T}^{gen}(B_{s}) (GeV)")
    h_painted.GetYaxis().SetTitle("#eta^{gen}(B_{s})")
    h_painted.GetZaxis().SetTitle("matched fraction")
    h_painted.GetZaxis().SetRangeUser(0, 1)

    canv = cms.cmsCanvas(f'c2d_{outname}',
                         h_painted.GetXaxis().GetXmin(), h_painted.GetXaxis().GetXmax(),
                         h_painted.GetYaxis().GetXmin(), h_painted.GetYaxis().GetXmax(),
                         "p_{T}^{gen}(B_{s}) (GeV)", "#eta^{gen}(B_{s})",
                         square=False, extraSpace=0.02, iPos=10
                        )
    canv.SetRightMargin(0.18)
    canv.cd()
    h_painted.Draw("COLZ SAME")

    canv.SaveAs(os.path.join(outdir, f"efficiency2d_{outname}.png"))
    canv.SaveAs(os.path.join(outdir, f"efficiency2d_{outname}.pdf"))

if __name__ == "__main__":
    args = get_arguments()
    with open(args.config, 'r') as f:
        config = json.load(f)

    files   = config.get('infiles', None)
    labels  = config.get('labels', None)
    outdir  = config.get('outdir', None)
    ref     = config.get('ref', None)
    compare = config.get('compare', None)
    ref2d     = config.get('ref2d', None)
    compare2d = config.get('compare2d', None)
    histocfg   = config.get('histo', {})
    extraText = config.get('extraText', None)
    
    # input files
    for f in files:
        if not os.path.isfile(f):
            print(f"File {f} does not exist. Exiting.")
            sys.exit(1)
        print(f" + {f}")

    # output directory
    os.makedirs(outdir, exist_ok=True)

    cms.ResetAdditionalInfo()
    for text in extraText:
        cms.AppendAdditionalInfo(text)
    print("---"*10+"\n")
    
    # --- 1D histo ---
    for outname, clist in histocfg.items():
        print(f"> {outname}")

        # legend
        legend = ROOT.TLegend(0.50, 0.75, 0.9, 0.9)
        legend.SetBorderSize(0)
        legend.SetFillStyle(0)
        legend.SetTextFont(42)
        legend.SetTextSize(0.032)
        
        x_lo, x_hi = 0, 100
        y_lo, y_hi = 0, -1.

        tokeep = [] # keep alive
        i = 0
        for h_cfg in clist:
            hname   = h_cfg[0]
            index   = h_cfg[2]
            file    = files[index]
            label   = ' '.join([labels[index], h_cfg[1]])
            print(f"   - {label} {h_cfg[1]}")
            
            f = ROOT.TFile(file)
            h = f.Get(hname)
            if not h : continue
            h = norm_hist(h)
            x_lo, x_hi = h.GetXaxis().GetXmin(), h.GetXaxis().GetXmax()
            y_lo, y_hi = 0, max(y_hi, 1.4*h.GetMaximum())

            tokeep.append(h)
            i += 1
        
        if len(tokeep) == 0 : continue
        canv = cms.cmsCanvas(f'c_{outname}', 
                             x_lo, x_hi, y_lo, y_hi, 
                             tokeep[0].GetXaxis().GetTitle(), '',
                             square=False, 
                             extraSpace=0.0, iPos=11
                            )

        canv.cd()
        for i, h in enumerate(tokeep):
            color = palette[i]
            cms.cmsDraw(h, "hist",
                        marker = 0,
                        msize  = 0,
                        mcolor = color,
                        lcolor = color,
                        lwidth = 2,
                        lstyle = ROOT.kSolid,
                        fstyle = 3004,
                        fcolor = color
            ) 
        
        legend.Draw()
        canv.SaveAs(os.path.join(outdir, f"{outname}.png"))
        canv.SaveAs(os.path.join(outdir, f"{outname}.pdf"))
        
            
    # --- efficiency (1D) ---
    for outname, clist in compare.items():
        # legend
        legend = ROOT.TLegend(0.50, 0.73, 0.83, 0.9)
        legend.SetBorderSize(0)
        legend.SetFillStyle(0)
        legend.SetTextFont(42)
        legend.SetTextSize(0.028)

        tokeep = [] # keep alive
        h_ref_total = None
        i = 0
        #for file, label, histo in zip(files, labels, clist):
        for h_cfg in clist:
            hname   = h_cfg[0]
            index   = h_cfg[2]
            file    = files[index]
            label   = ' '.join([labels[index], h_cfg[1]])
            print(f"   - {label} {h_cfg[1]}")

            f = ROOT.TFile(file)
            h_den = f.Get(ref)
            h_num = f.Get(hname)

            if h_ref_total is None:
                h_ref_total = h_den.Clone(f"h_ref_total_{outname}")
                h_ref_total.SetDirectory(0)
                h_ref_total = norm_hist(h_ref_total)


            g_eff = ROOT.TGraphAsymmErrors(h_num, h_den, "cp")
            g_eff.SetName(f"graph_{hname}_{label}")
            style_efficiency(g_eff, color=palette[i % len(palette)], marker=20)
            tokeep.append(g_eff)
            
            x_lo, x_hi = g_eff.GetXaxis().GetXmin(), g_eff.GetXaxis().GetXmax()
            y_lo, y_hi = 0, 1.5
            
            legend.AddEntry(g_eff, label, "lp")
            i += 1

        canv = cms.cmsCanvas(f'c_{outname}',
                             x_lo, x_hi, y_lo, y_hi,
                             "p^{gen}_{T}(B_{s}) (GeV)", "matched fraction",
                             square=False,
                             extraSpace=0.0, iPos=11
                            )

        canv.cd()
        if h_ref_total:
            scale = 0.9 / h_ref_total.GetMaximum()
            h_ref_scaled = h_ref_total.Clone(f"h_ref_scaled_{outname}")
            h_ref_scaled.SetDirectory(0)
            h_ref_scaled.Scale(scale)

            cms.cmsDraw(h_ref_scaled, "hist",
                        marker = 0,
                        msize  = 0,
                        mcolor = palette[4],
                        lcolor = palette[4],
                        lwidth = 0,
                        fstyle = 1001,
                        fcolor = palette[4],
                        alpha  = 0.4
            )
            legend.AddEntry(h_ref_scaled, "total B_{s}", "f")

        line = ROOT.TLine(x_lo, 1, x_hi, 1)
        line.SetLineColor(ROOT.kBlack)
        line.SetLineStyle(ROOT.kDashed)
        line.Draw("same")
        for h in tokeep:
            cms.cmsDraw(h, "EP",
                        marker = h.GetMarkerStyle(),
                        msize  = h.GetMarkerSize(),
                        mcolor = h.GetMarkerColor(),
                        lcolor = h.GetLineColor(),
                        lwidth = h.GetLineWidth(),
                        lstyle = h.GetLineStyle(),
                        fstyle = h.GetFillStyle(),
                        fcolor = h.GetFillColor()
            ) 
        
        legend.Draw()
        canv.SaveAs(os.path.join(outdir, f"efficiency_{outname}.png"))
        canv.SaveAs(os.path.join(outdir, f"efficiency_{outname}.pdf"))
    
    # --- efficiency (2D) ---
    if compare2d:
        print("---"*10+"\n")
        for outname, h_cfg in compare2d.items():
            hname = h_cfg[0]
            index = h_cfg[1]
            file  = files[index]
            print(f"   - 2D {outname} : {hname}")
            plot_2d_efficiency(file, hname, ref2d, outname, outdir)