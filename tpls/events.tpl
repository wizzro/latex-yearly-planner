% Calendar events are drawn in zero-size pictures, so they never move anything else on the page:
% handwriting stays aligned when a planner is replaced by a newer build of itself.
\newlength{\myLenEventX}
\setlength{\myLenEventX}{ {{- if .Cfg.AMPMTime}}11mm{{else}}5.5mm{{end -}} }
\newcommand{\myEvents}[2]{%
  \ifcsname myEvents-#1-#2\endcsname%
    \leavevmode{\setlength{\unitlength}{5mm}\begin{picture}(0,0)\csname myEvents-#1-#2\endcsname\end{picture}}%
  \fi%
}
\newcommand{\myEventFit}[2]{\adjustbox{max width=\dimexpr#1\relax}{#2}}
% {row}{lane}{rows}: bar for the duration of an event; a row is half an hour
\newcommand{\myEventBar}[3]{%
  \put(0,-#1){\hspace*{\dimexpr\myLenEventX+1.2mm*#2\relax}\raisebox{\dimexpr-1.55mm-5mm*#3\relax}[0pt][0pt]{%
    \textcolor{\myColorGray}{\rule{1.5pt}{\dimexpr5mm*#3-.6mm\relax}}}}%
}
% {row}{lanes}{text}
\newcommand{\myEventRow}[3]{%
  \put(0,-#1){\hspace*{\dimexpr\myLenEventX+1.2mm*#2+.3mm\relax}\raisebox{-5.2mm}[0pt][0pt]{%
    \myEventFit{\linewidth-\myLenEventX-1.2mm*#2-.8mm}{\footnotesize#3}}}%
}
% {text}: all-day events, right of the schedule title
\newcommand{\myEventAllDay}[1]{\put(0,0){\makebox[\linewidth][r]{\myEventFit{\linewidth-17mm}{\footnotesize\textbf{#1}}}}}
% {line}{text}
\newcommand{\myEventWeek}[2]{\put(0,-#1){\raisebox{-5.6mm}[0pt][0pt]{\myEventFit{\linewidth}{\footnotesize#2}}}}
\newcommand{\myEventMonth}[2]{\put(0,0){\raisebox{\dimexpr-4.2mm-2.4mm*#1\relax}[0pt][0pt]{\hspace*{.5mm}\myEventFit{\linewidth-1mm}{\tiny#2}}}}

\InputIfFileExists{events.tex}{}{}
