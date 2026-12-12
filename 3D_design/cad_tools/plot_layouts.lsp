;; Plot every paper-space layout (page setup made by the build: DWG to PDF, ISO A3/A2 full bleed,
;; 1:1, Monochrome.ctb) to its own PDF in docs/drawings.
;; Set *root* (repository folder, forward slashes, trailing /) and *rev* before loading, e.g.
;;   (setq *root* "C:/path/to/windsensor/" *rev* "B") (load (strcat *root* "3D_design/cad_tools/plot_layouts.lsp"))
;; Note: ZWCAD opens every PDF in the viewer after plotting.
(vl-load-com)
(if (not (and *root* *rev*)) (progn (princ "\nSet *root* and *rev* first.") (exit)))
(setq *dst* (strcat *root* "docs/drawings/"))
(setq *pl* (open (strcat *root* "3D_design/cad_tools/out/plot.log") "w"))
(defun pl (s) (write-line (vl-princ-to-string s) *pl*))
(setvar "BACKGROUNDPLOT" 0)
(setq doc (vla-get-ActiveDocument (vlax-get-acad-object)))
(setq names nil)
(vlax-for l (vla-get-Layouts doc)
  (if (/= (vla-get-Name l) "Model") (setq names (cons (vla-get-Name l) names))))
(setq names (acad_strlsort names))
(foreach n names
  (setvar "CTAB" n)
  (setq lay (vla-get-ActiveLayout doc))
  (vla-Regen doc acAllViewports)
  (setq f (strcat *dst* "windsensor_rev_" *rev* "_sheet" (vl-string-translate " ,/" "___" n) ".pdf"))
  (pl (list n (vla-get-CanonicalMediaName lay) (vl-catch-all-apply 'vla-PlotToFile (list (vla-get-Plot doc) f)))))
(setvar "CTAB" "Model")
(close *pl*)
(princ)
