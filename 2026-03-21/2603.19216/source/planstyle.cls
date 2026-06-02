%%%%%%%%%
%
% Style file used by UC Berkeley RAIL.
% This is an edited version of the Google DeepMind tech report template, used under CC Licence, obtained from tex sources of Google DeepMind arxiv papers. There are several changes including font sizes, abstract formatting, title formatting, figure formatting, colors, and math fonts which are allowed per the license.
% 
%
% Use it in the following way, with the full set of option possible:
% \documentclass[11pt, a4paper, twocolumn, logo, copyright, nonumbering, 
% internal]{mystyle} 
%
% Options:
%    - 11pt: Sets the normal font size of the text. Can be only 10, 11, 12pt.
%    - a4paper: Paper size. Usually would not adjust.
%    - twocolumn: Makes the paper into two column mode; single column by default.
%    - logo: Adds the UIUC logo to the top left and PLAN logo to the right. No logo included if left out.
%    - copyright: Add a copyright statement to the first page of the paper in the left footnote
%    - nonumbering: Uses unnumbered sections.
%    - internal: for internal only docs that should not be shared externally. 
%           Can only use techreportnumber with this option.
%
% Date of Paper
%   The report is by default given the current date in the top right. If you want to fix the 
%   date: add the date to your preamble with your own date as follows:
%   \renewcommand{\today}{1 January 2000}
%
% Confidentiality
%   Change the confidentiality statement for internal docs by adding this in the preamble 
%   \renewcommand{\internal}{Confidential.}
%   
% ----------------
% Licence: This template is released under the Creative Commons licence 
% Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)
%
%
% Known issues:
%   - Package todonotes does not work in the abstract
%
% Version history: 
% v0.1 - Jan 2024: Obtained from arxiv papers
% v0.2 - Feb 2024: revised some details
% v0.3 - May 2025: IL: revised to UIUC style
% %%%%%%%%%%%%%%%


\NeedsTeXFormat{LaTeX2e}

% Palatino font %%%%---- to switch to computer modern font, comment next three lines, and line 126
\RequirePackage{tgpagella} % text only
\RequirePackage{mathpazo}  % math & text
\RequirePackage{inconsolata} % for tt font



%%======== Pckage options and base class ========
\RequirePackage{tcolorbox}
\RequirePackage{xifthen}
\RequirePackage{background}
\newboolean{nonumbering}
\newboolean{logo}
\newboolean{address}
\newboolean{copyright}
\newboolean{internal}
\newboolean{teaser}
\DeclareOption{nonumbering}{\setboolean{nonumbering}{true}}
\DeclareOption{logo}{\setboolean{logo}{true}}
\DeclareOption{address}{\setboolean{address}{true}}
\DeclareOption{copyright}{\setboolean{copyright}{true}}
\DeclareOption{internal}{\setboolean{internal}{true}}
\DeclareOption{teaser}{\setboolean{teaser}{true}}
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{extarticle}}
\ProcessOptions
\LoadClass{extarticle}

%%======== Packages Required ========
% Fonts and language
\AtEndOfClass{\RequirePackage[tracking=smallcaps]{microtype}}
\RequirePackage[utf8]{inputenc}
\RequirePackage[english]{babel}
\RequirePackage{amsthm, amsmath, amsfonts, amssymb}
\RequirePackage{cmap}
\RequirePackage[T1]{fontenc}
\RequirePackage{url}
\RequirePackage{pifont}
\RequirePackage{textcomp} % For copyright symbol styling
\RequirePackage[overload]{textcase}
%\RequirePackage{balance}
%% *Graphics, tables and other formatting
\RequirePackage{graphicx}
\RequirePackage{colortbl}

\RequirePackage{booktabs}
\RequirePackage{changepage}
\RequirePackage{enumitem} % For reducing bullet list item separation
\RequirePackage{tabularx}
\RequirePackage{datetime}
% Headers and footers
\RequirePackage{fancyhdr}  % custom headers/footers
\RequirePackage{lastpage}  % Number of pages in the document
% Lists and their spacing
\RequirePackage{enumitem}
\setlist[itemize]{noitemsep}
\setlist[enumerate]{noitemsep}
% % Title, Abstract, Bibliography
\RequirePackage[explicit]{titlesec}
\RequirePackage{bibentry}
\RequirePackage{mdframed}
\RequirePackage{caption}
\RequirePackage{needspace}


\definecolor{IllinoisBlue}{HTML}{13294B}
\definecolor{IllinoisOrange}{HTML}{FF5F05}
\definecolor{SoftBeige}{HTML}{FEF5E7}
\definecolor{YaleBlue}{HTML}{2A5487}
\definecolor{CustomRed}{RGB}{233, 93, 34}      % #E95D22
\definecolor{CustomOrange}{RGB}{245, 132, 38}  % #F58426
\definecolor{CustomPeach}{RGB}{255, 165, 82}   % #FFA552
\definecolor{CustomLightOrange}{RGB}{255, 204, 128} % #FFCC80
\definecolor{CustomYellow}{RGB}{255, 220, 148} % #FFD28E
\definecolor{CustomDarkGray}{RGB}{80, 80, 80}
\definecolor{CustomTeal}{HTML}{008080}   % classic teal
\definecolor{BrightTeal}{HTML}{00A6A6}
\definecolor{CustomMint}{HTML}{50C99A}
\definecolor{CustomPink}{HTML}{FF828F}
\definecolor{CustomPurple}{HTML}{884AB2}
\definecolor{CustomLightPurple}{HTML}{C497FF}
\definecolor{CustomLightLightPurple}{HTML}{E6DEFF}

\RequirePackage[colorlinks=true, allcolors=IllinoisOrange]{hyperref}

%%======== Can use any of these fonts ========
% \RequirePackage{charter}
% \RequirePackage[scaled]{helvet}
% \RequirePackage{bookman}
% \RequirePackage{times}
% \RequirePackage[default]{opensans} %fosfamily
%\usepackage{antpolt}
% Math fonts
% \RequirePackage{mathpazo} % Palatino
%\usepackage{euler} % for math fints

% Use Bitstream Charter as the main font. Does not include a typewriter font.
\RequirePackage{XCharter} %%%%---- to switch to computer modern font, comment this line, and lines 47-49
% \RequirePackage[xcharter,bigdelims,vvarbb]{newtxmath}
% \RequirePackage{libertine}
% \RequirePackage{libertinust1math}
% \RequirePackage[p]{zlmtt} % for teletype, lmodern's typewriter font


% Use the typewriter font from lmodern, scaled up to match Charter's xheight.
% You may wish to add the "p" option to use the proportional font instead of
% the monospaced one, which might look nicer in cases where you do not need
% aligned columns
\RequirePackage[scaled=1.1]{zlmtt}
% \RequirePackage{libertine}
% \RequirePackage{libertinust1math}

%%======== Margins and column spacing ========
\RequirePackage[left=1.9cm,%
right=1.9cm,%
top=3cm,%
bottom=2.5cm,%
headheight=40pt,%
headsep=20pt,%
%showframe, % for testing
letterpaper]{geometry}%
\setlength{\columnsep}{15pt} % Distance between the two columns of text
%\setlength{\parindent}{0pt}
\setlength{\parskip}{0.5\baselineskip}

%% *Custom font sizes and styles
\newcommand{\watermarkfont}{\color{black50}\normalfont\fontsize{10}{12}\selectfont}
\newcommand{\headerfont}{\color{IllinoisOrange}\normalfont\sffamily\fontsize{8}{10}\selectfont}
\newcommand{\titlefont}{\centering\bfseries\fontsize{18}{20}\selectfont} %%%%---- title font/color
\newcommand{\datesfont}{\normalfont\sffamily\itshape\fontsize{8}{10}\selectfont}
\newcommand\urlheaderfont{\color{IllinoisOrange}\fontsize{8}{10}\selectfont}
\newcommand{\absfont}{\linespread{1.1}\fontsize{10}{12}\color{black}\selectfont}
\newcommand{\keywordstitlefont}{\bfseries\linespread{1.2}\fontsize{8}{10}\selectfont}
\newcommand{\keywordsfont}{\itshape\linespread{1.2}\fontsize{11}{12}\selectfont}
\newcommand{\copyrightfont}{\normalfont\fontsize{7}{9}\selectfont}
\newcommand{\footerfont}{\color{black}\normalfont\fontsize{8}{10}\selectfont}
\newcommand{\subjectfont}{\color{white}\bfseries\fontsize{10}{12}\selectfont}
\newcommand{\headingfont}{\color{IllinoisOrange}\bfseries\fontsize{13}{14}\selectfont}
\newcommand{\insertteaserfigure}{}  % Teaser content macro empty by default

\newcommand{\keywords}[1]{\def\@keywords{#1}}
\newtoks\correspondingauthor
\newtoks\paperurl
\newtoks\reportnumber

% Dates and Times for footer
%\newdateformat{monthyeardate}{\THEDAY{ }\monthname[\THEMONTH] \THEYEAR}
% ISO-8601 date format
\newdateformat{monthyeardate}{\THEYEAR-\THEMONTH-\THEDAY}
\setcounter{secnumdepth}{3}
\ifthenelse{\boolean{nonumbering}}{\setcounter{secnumdepth}{0}}{}

%%========  Author and affiliation ========
\RequirePackage{authblk}
\setlength{\affilsep}{0em}
\renewcommand\Authfont{\centering\normalfont\fontsize{10}{14}\selectfont}
\renewcommand\Affilfont{\centering\normalfont\fontsize{10}{20}\selectfont}
\makeatletter
\renewcommand\AB@affilsepx{, \protect\Affilfont}
\makeatother
\renewcommand\Authands{, and }

\newcommand{\internalonly}{Confidential. Do not distribute.}
\newcommand{\copyrightext}{\footerfont \textcopyright\, \the\year{} }
\backgroundsetup{contents={}} 

% \ifthenelse{\boolean{internal}}{
%   \backgroundsetup{
%     contents={\textsf{INTERNAL — DO NOT DISTRIBUTE}},
%     color=IllinoisOrange,
%     opacity=0.2,
%     scale=4,
%   }
% }{}

%%======== Header and Footer Content ========
%
% Header and Footer for the first page
% Pick ONE logo height for both:
\newcommand{\logoheight}{20pt} % tweak: 12–18pt typical
% Ensure header has enough vertical space:
\setlength{\headheight}{22pt}  % must be >= logoheight + a bit
% Helper: vertically center the graphic in the header line
\newcommand{\headlogo}[1]{%
  \raisebox{0pt}[\height][\depth]{\includegraphics[height=\logoheight]{#1}}%
}

\pagestyle{fancy}
\fancypagestyle{firststyle}{
  \fancyhf{} % clear
  \fancyhead[L]{%
    \ifthenelse{\boolean{logo}}{\headlogo{assets/logos/uiuclogo}}{}%
  }
  \fancyhead[R]{%
    \ifthenelse{\boolean{logo}}{\headlogo{assets/logos/plan-logo-full.pdf}}{}%
  }
  \renewcommand{\headrulewidth}{0pt} % optional
}
\fancyhead[L]{}
\fancyhead[C]{}
\renewcommand{\headrulewidth}{0pt}
\renewcommand{\footrulewidth}{1pt}
%

% --- Abstract logo support ---
\newcommand{\abstractlogopath}{}      % empty = disabled
\newcommand{\abstractlogoheight}{10mm} % default size
\newcommand{\setabstractlogo}[2][10mm]{%
  \renewcommand{\abstractlogoheight}{#1}%
  \renewcommand{\abstractlogopath}{#2}%
}

% Header and footer rules (coloured).
\renewcommand{\headrulewidth}{1pt}
% \renewcommand{\footrulewidth}{1pt}
\let\DefaultHeadRule\headrule
\let\DefaultFootRule\footrule
\renewcommand{\headrule}{\color{black}\DefaultHeadRule}
\renewcommand{\footrule}{\textcolor{black}{\DefaultFootRule}}

\tcbset{
    titlebox/.style={
        colback=SoftBeige, % Background color of the box
        colframe=IllinoisBlue, % Border color of the box
        boxrule=0.5mm, % Border thickness
        arc=2mm,       % Rounded corners
        auto outer arc,
        left=1mm,      % Left padding
        right=1mm,     % Right padding
        top=1mm,       % Top padding
        bottom=1mm,    % Bottom padding
    }
}

\renewenvironment{abstract}
{\par\noindent\\  \ignorespaces}
{\par\bigskip}

\newcommand{\abstractbox}[1]{%
  \begin{center}
    \begin{tikzpicture}
      \node (absbox) [
        fill=CustomPurple!2,
        draw=IllinoisOrange,
        line width=0.5mm,
        rounded corners=2mm,
        inner xsep=4mm,
        inner ysep=4mm,
        align=justify,
        text width=0.95\linewidth
      ] {%
        \absfont
        #1
      };

      % --- bottom-left logo inside the box (only if set) ---
      \ifx\abstractlogopath\empty\relax
      \else
        \node[anchor=south east] at ([xshift=-1.5mm,yshift=0mm]absbox.south east) {%
          \includegraphics[height=\abstractlogoheight]{\abstractlogopath}%
        };
      \fi
    \end{tikzpicture}
  \end{center}
}
% % tcolorbox does not work for for two-column
% \newcommand{\abstractbox}[1]{%
%   \begin{center}
%     \begin{tikzpicture}
%       \node[
%         fill=CustomPurple!2,
%         draw=IllinoisOrange,
%         line width=0.5mm,
%         rounded corners=2mm,
%         inner xsep=4mm,
%         inner ysep=4mm,
%         align=justify,
%         text width=0.95\linewidth
%       ] {
%         \absfont
%         #1
%       };
%     \end{tikzpicture}
%   \end{center}
% }


%%========  Bibliography using bibtex ========


\addto{\captionsenglish}{\renewcommand{\refname}{References}}
\newcommand{\citeas}[1]{\Needspace*{8\baselineskip}\noindent\bibentry{#1}}
% Uncomment the next line if you want the  numbered refs to be "1." instead of "[1]".
%\makeatletter \renewcommand\@biblabel[1]{#1.} \makeatother

%%======== Abstract and section formatting ========


\def\xabstract{abstract}
\long\def\abstract#1\end#2{\def\two{#2}\ifx\two\xabstract
	\long\gdef\theabstract{\ignorespaces#1}
	\def\go{\end{abstract}}\else
\typeout{^^J^^J PLEASE DO NOT USE ANY \string\begin\space \string\end^^J
	COMMANDS WITHIN ABSTRACT^^J^^J}#1\end{#2}
\gdef\theabstract{\vskip12pt BADLY FORMED ABSTRACT: PLEASE DO
NOT USE {\tt\string\begin...\string\end} COMMANDS WITHIN
THE ABSTRACT\vskip12pt}\let\go\relax\fi
\go}

% Define an environment with abstract content and styling
% \makeatletter
% \newcommand{\abscontent}{
% 	\noindent
% 	\parbox{\dimexpr\linewidth}{\textcolor{IllinoisOrange}{\textbf{Abstract.}} \absfont \theabstract}
% 	\@ifundefined{@keywords}{}{
% 		\vskip1em \noindent \keywordsfont  Keywords: \@keywords}
% }

% \newcommand{\HorRule}{{\color{IllinoisOrange}\rule{\textwidth}{1pt}}} %

% \if@twocolumn%
% \renewcommand{\maketitle}{
% 	\twocolumn[
% 		\vphantom{a}
%         \vspace{-8mm}
%         \bgroup\setlength{\parindent}{0pt}
% 		%\begin{adjustwidth}{12pt}{12pt}
% 		\begin{center}
% 			{
%                     \centering
%                     \vskip-0.5cm
%                      \HorRule
%                     \vskip1pt
% 				{\centering \titlefont \@title\par}
% 				{\centering \@author\par}
%                 \vskip-7pt%
%                 \HorRule
%                 \vskip-0.5cm
% 			}%
% 		\end{center}
% 	%\end{adjustwidth}
% 	\egroup

%         % === INSERT TEASER IF OPTION IS SET ===
%     \ifthenelse{\boolean{teaser}}{
%         \insertteaserfigure
%     }{}

    
% 	% === ABSTRACT ===
%     \abstractbox{\abscontent}
    
% 	\thispagestyle{firststyle}
% 	]
	
% }%
% \else% \@twocolumnfalse
% \renewcommand{\maketitle}
% {
% \vphantom{a}
% \vspace{-12mm}
% \bgroup\setlength{\parindent}{0pt}
% 		%\begin{adjustwidth}{12pt}{12pt}
% 		\begin{center}
% 			{
%                     \centering
%                     \vskip-0.5cm
%                      \HorRule
%                     \vskip-5pt
% 				{\centering \titlefont \@title\par}
% 				{\centering \@author\par}
%                 \vskip-10pt%
%                 \HorRule
%                 \vskip-0.5cm
% 			}%
% 		\end{center}
% 	%\end{adjustwidth}
% 	\egroup

%       % === INSERT TEASER IF OPTION IS SET ===
%     \ifthenelse{\boolean{teaser}}{
%         \insertteaserfigure
%     }{}

%     % === ABSTRACT ===
%      \abstractbox{\abscontent}
    
%  	\thispagestyle{firststyle}
% }%
% \fi
% \makeatother

\makeatletter
\newcommand{\abscontent}{
    \noindent
    \parbox{\dimexpr\linewidth}{\textcolor{IllinoisOrange}{\textbf{Abstract.}} \absfont \theabstract}
    \@ifundefined{@keywords}{}{
        \vskip1em \noindent \keywordsfont  Keywords: \@keywords}
}

\newcommand{\HorRule}{{\color{IllinoisOrange}\rule{\textwidth}{1pt}}}

\if@twocolumn%
\renewcommand{\maketitle}{
    \twocolumn[
        \vphantom{a}
        \vspace{-8mm}
        \bgroup
            \setlength{\parindent}{0pt}
            \centering % Centers the rules and author
            
            \vskip-0.5cm
            \HorRule
            \vskip 10pt 
            
            % --- FIX START: Use parbox for title ---
            % We create a box the width of the page, and center the text INSIDE it.
            \parbox{\textwidth}{
                \centering 
                \titlefont \@title
            }
            % --- FIX END ---
            
            \vskip 10pt
            {\@author\par}
            
            \vskip 4pt
            \HorRule
            \vskip 1cm
        \egroup

        % === INSERT TEASER ===
        \ifthenelse{\boolean{teaser}}{
            \insertteaserfigure
        }{}

        % === ABSTRACT ===
        \abstractbox{\abscontent}
        \thispagestyle{firststyle}
    ]
}%
\else% \@twocolumnfalse
\renewcommand{\maketitle}
{
    \vphantom{a}
    \vspace{-12mm}
    \bgroup
        \setlength{\parindent}{0pt}
        \centering
        
        \vskip-0.5cm
        \HorRule
        \vskip 10pt
        
        % --- FIX START: Same logic for one column ---
        \parbox{\textwidth}{
            \centering 
            \titlefont \@title
        }
        % --- FIX END ---
        
        \vskip 10pt
        {\@author\par}
        
        \vskip 4pt
        \HorRule
        \vskip 1cm
    \egroup

    % === INSERT TEASER ===
    \ifthenelse{\boolean{teaser}}{
        \insertteaserfigure
    }{}

    % === ABSTRACT ===
    \abstractbox{\abscontent}
    \thispagestyle{firststyle}
}%
\fi
\makeatother

\titleformat{\section}
{\large\bfseries\headingfont}
{\thesection.}
{0.5em}
%{\MakeUppercase{#1}}[]
{#1}
[]

\titleformat{name=\section,numberless}
{\large\bfseries\headingfont}
{}
{0em}
%{\MakeUppercase{#1}}[]
{#1}
[]
\titleformat{\subsection}
{\bfseries}
{\thesubsection.}
{0.5em}
{#1}
[]
\titleformat{\subsubsection}% [runin] If want to have inline for the subsubsect
{\bfseries\itshape}
{\thesubsubsection.}
{0.5em}
{#1}
[]


\titlespacing*{\section}{0pc}{3ex plus4pt minus3pt}{5pt}
%\titlespacing*{\section}{0pc}{1ex }{\baselineskip}
\titlespacing*{\subsection}{0pc}{2.5ex plus3pt minus2pt}{2pt}
\titlespacing*{\subsubsection}{0pc}{2ex plus2.5pt minus1.5pt}{2pt}
%\titlespacing*{\paragraph}{0pc}{2ex plus2pt minus1pt}{0pt}

%%======== Captions in tables and figures ========
\DeclareCaptionLabelSeparator{pipe}{:~}% or $\vert$
\captionsetup{labelfont={}, %{bf,sf},%
labelsep=space,%
labelfont=bf,  
figurename=Figure,%
labelsep=pipe,
singlelinecheck=off,
%justification=centering
}
% Reduce vertical spacing
\setlength{\abovecaptionskip}{0pt}
\setlength{\belowcaptionskip}{0pt}