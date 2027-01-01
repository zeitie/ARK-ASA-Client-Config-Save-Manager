"""
ARK ASA - Client Configuration Manager (CCM)
==============================================

Autor: zeitie (Idee, Konzept, Grafiken), KI + PI-Agent + vscode [Qwen3.8 27B, DeepSeek4.1 Flash 1017] (GUI, Python-Skript, GitHub-Integration)
Datum: 2025-04-05
Beschreibung:
    Ein Python-basiertes GUI-Werkzeug zur Verwaltung von ARK Survival Ascended (ARK ASA) 
    Client-Konfigurationen. Ermöglicht sichere Speicherung und Wiederherstellung von 
    Spielständen, Konfigurationen, Maps und Mod-Settings über eine grafische Oberfläche.

Funktionen:
    - Sichern von ARK-Clientdateien (Maps, Konfigurationen, Charaktere, SaveGames, etc.)
    - Wiederherstellen von Sicherungen in das ARK-ShooterGame-Verzeichnis
    - Automatisches Speichern bei Client-Beendigung (nur nach Benutzerbestätigung)
    - GUI mit Echtzeit-Monitoring (CPU, RAM) des ARK-Clients
    - Verwaltung mehrerer benannter Sicherungen (CCM-SAVES)
    - Starten/Stoppen und Überwachen des ARK-Clients (ArkAscended.exe)

Verzeichnisstruktur:
    CCM-Hauptverzeichnis/
    ├── ccm.py               # Hauptprogramm (Windows und Linux)
    ├── ccm.bat              # Startskript (Windows)
    ├── ccm.sh               # Startskript (Linux, nutzt .venv)
    ├── ccm.ini              # Konfiguration für BEIDE Systeme (siehe [SETUP])
    ├── saves/               # CCM-Sicherungen (ZIP), relativ zum Skript
    └── .venv/               # optional: virtuelle Python-Umgebung (Linux)

    Die zur Laufzeit benötigten Grafiken (Dino-Sprites und die vier
    Hintergrund-Kacheln) sind in ccm.py eingebettet. Der Ordner assets/
    wird nur für die Entwicklungswerkzeuge benötigt, nicht zum Starten.

Voraussetzungen:
    - Python 3.8+ (empfohlen 3.11+), tkinter inklusive
    - pip install psutil
    - Windows: ccm.bat starten (setzt das Arbeitsverzeichnis korrekt)
    - Linux:   ./ccm.sh  oder  python3 ccm.py

ARK-ShooterGame-Verzeichnis:
    ShooterGame/
    ├── Binaries/Win64/ArkAscended.exe     → ARK-Client (ArkAscended.exe)
    └── Saved/                             → Spielstände und Konfigurationen
        ├── Config/                        → Konfigurationsdateien
        ├── DinoExports/                   → Exportierte Dinos
        ├── LocalProfiles/                 → Benutzerprofile
        ├── SavedArksLocal/                → Maps und Charakterdaten
        │   ├── Astraeos_WP/               → Astraeos Map
        │   ├── Forglar/                   → Forglar Map
        │   └── GameChar.arkcharactersetting   → Charakterdatei
        └── SaveGames/                     → Mod-Daten

Hinweis:
    Dieses Skript ist für den Client-Nutzung konzipiert und nicht für Server-Administration.


🔄 Dieses Skript:
- nutzt `tkinter` für die GUI,
- sichert relevante ARK-Verzeichnisse als ZIP-Datei,
- stellt Sicherungen wieder her,
- startet oder stoppt den ARK-Client,
- zeigt CPU- und RAM-Nutzung des Clients an.
- prüft beim Start, ob Sicherungen vorhanden sind – andernfalls wird eine „Initial“-Sicherung erstellt,
- zeigt alle vorhandenen Sicherungen in einem Dropdown-Menü zur Auswahl,
- überwacht den ARK-Client nach dem Start und bietet eine automatische Sicherung nach Spielende an,
- stellt sicher, dass nur eine Instanz des Programms gleichzeitig läuft (Single-Instance-Lock).
"""

"""
 ┌──────────────────────┬─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
 │ Funktion             │ Änderung                                                                                                                        │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Single-Instance-Lock │ zweite Instanz wird blockiert (msvcrt unter Windows, fcntl unter Linux), Fehlerdialog                                           │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Konfiguration        │ ccm.ini wird mit Defaults geladen, Warnung bei fehlender Datei; neuer [LAUNCH]-Abschnitt (method = steam)                       │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Wiederherstellen     │ Jetzt sicher über Temp-Verzeichnis: ZIP wird zuerst extrahiert, dann Ordner gelöscht und Dateien verschoben; Fehlerdialog bei   │
 │                      │ Fehlern statt abbruchempfindlichem extractall                                                                                   │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ ARK starten          │ Start-Methode per Konfigurationsdatei; steam via steam://rungameid/2399830 (Steam-URI, wie im Linux-Skript); proton/wine →      │
 │                      │ Hinweisdialog „nur Linux“                                                                                                       │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ AutoSave             │ Thread-sicher: Dialog wird über root.after(0, ...) im Haupt-Thread gezeigt (verhindert Tk-Crash aus dem Monitoring-Thread)      │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Header-Animation     │ Vier scrollende Ebenen: Landschaft (3 px/s), Fernbegrünung (4,2 px/s), Baumreihe (5,8 px/s),                                    │
 │                      │ Vordergrundflora (9 px/s, vor den Dinos); zehn Dinos laufen zufällig von links oder rechts                                      │
 │                      │ ein (Tempo: Brontosaurus < Mammut < Carbonemys = Iguanodon < Stego = Dimetrodon <                                               │
 │                      │ Pachyrhino < Spino < Raptor < Ptera, Ptera fliegt auf Baumwipfelhöhe); je zwei Phasen                                           │
 │                      │ (Flügel schwingt); Grundlinie = Unterkante der Unterzeile (16 px Abstand)                                                       │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Sprite-Daten         │ In ccm.py gepackt (3 Bit je Pixel + eigene RGB-Palette mit max. 7 Farben, zlib + Base85); PNG-Export/-Import                    │
 │                      │ mit tools/sprites.py, bearbeiten im Zeichenprogramm und zurückpacken                                                            │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ GUI                  │ Modernes Dark Theme mit Karten-Layout (Neue Sicherung / Vorhandene Sicherungen / ARK Client), Header, selbst erzeugte PNG-Icons │
 │                      │ (ohne externe Dateien)                                                                                                          │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Dropdown-Logik       │ Auswahl ersetzt das Datum durch heutig, setzt #N auf #1 zurück und erhöht den Zähler, falls der Name existiert                  │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Ressourcen-Anzeige   │ Farbiger Lauf-Indikator (●/○), Liste sortiert, Fehlerbehandlung                                                                 │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Kleineres            │ name.strip() beim Sichern, ARK_FILES-Konstante, create_initial_backup prüft Verzeichnis-Existenz.                               │
 |                      | ccm.ini um [LAUNCH] method = steam ergänzt.                                                                                     |
 └──────────────────────┴─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

"""



import os
import sys
import re
import json
import math
import struct
import time
import queue
import base64
import zlib
import shutil
import zipfile
import threading
import webbrowser
import urllib.error
import urllib.parse
import urllib.request
import psutil
import tkinter as tk
from tkinter import messagebox
from tkinter import ttk
from zipfile import BadZipFile, ZipFile, ZipInfo
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from typing import BinaryIO, Iterable
import subprocess
import configparser
import datetime
import platform
import random

# === ASSET_PNG (automatisch erzeugt: tools/embed_assets.py) ===
ASSET_PNG = {
    # Landschaftspanorama (Berge, Grasband)
    "landschaft_endlos": (
        "iBL{Q4GJ0x0000DNk~Le0007H0003F2nGNE04J6U9RL6#5@|z2P-$ah003x#oqAPNm2J27{XEa=ghltFS#)=Ix3nO!=x(G-K"
        "@^o1P(&#a6c7+a0Z|MTL{LFRP*DK`6HpZR$GhJ>#<vglKKbXtJ+E<%Ij<RG9^L?mrbY%vCBQ5IL`5gYJ6jmjJv_bW*hN4D1V"
        "92bpy?l&5Gx%WmJ0q)+jt6~fBcNxKU)8H-2ZCCAZ9`!01yrU&=nXPp9lan002ZwNsLVd0Db@fU=IxS4*~#w1pttZ_we)r03r"
        "Ru2mFia|KN~+vFblK-qqOz0K^giIw|CT;DG;u14HAZ01$Nr0EqqD!+#lng0qFO95XVKDd(mvmk=KkkQg5*9~Kz+KYA7b3BVa"
        "x0AnBrm>?2F0w$0HZa^8xfdmi_LO=jW1o0pc$b&Et2m=3)+5f*Sk(rwKk2i^lO^Xi;2~DIcD=MkU(#;|xnRJ)Lm}n+lDuo%4"
        "5SGZ)riUgb#%e1lM2AH)gP0-lOlCp=GcqPcJ}@RqL5I$a@(+vDrvEc=!as?I|63eGp6(hNmO!^MF`>uC#{`E(GU;In^vJM4W"
        "^@8Gh@KQ3#Ehr=(@o-;{)u79Ou9)-R8&lK0^KMvF+MCHDKRW2TFxcZKb~n685Y5$tH>+T_e96W#3wR?=(hi=(53!qG(lTIA@"
        "ILd0{<0}kBJXa`0r8)3IS<y3H}Ny@`?(P%n<*`z?dK=L;jy#{ByVeZs$Mum=LU@{9hDAG6n#>u)F(18~|)N0NclQcmFi*?rx"
        "s}0GS71B>F%3F{c60Tn7L-_8(5H0RU<N0R6ZA!v$0WaQPqr+|L4&;*<a7SpKUTfB_1i0R~_J9uNQ#kN^cx0SjOSY=9kb08YR"
        "ScmOZp1N=Y`2mv|}2BJU=hyw{A1sFgY$N)JY4-|kRPzEYM6{rCXpb4~qHqZfjKpz+YLtqR{fGIEo7Qhl%0c&6j?0`LR08YRe"
        "xByqM2e<<d;0e5d57-NQfgkV(0U!_rfnX2<LO~da0FfXHM1vR*2jW2jNCe3s1*C#BkPb3HCddLgAQ$9;d{77ufP<h26oV3Q7"
        "#snm;21a#%0M}&1XZ9K)PP!02kOB|&;U+@MsNl+fo9MGT0t9V2j@Wt=mZx*7w85(pcnLkesCFF0aw8wxCVy6Fc<+hz$mx{#="
        "vcG2iybW;68W&Cc#561s;JJ@EAM+vtSN91JA)ccnKE3EASe;0dK)O@E)vyRqz3P0-wPb@D+RmKfq700XD%eum%2rZLkA&Aqa"
        "vY6oiJb5Dp?hM2HMgAS%QP(I9q+1LA_XAzp|N5`cstIwS&#LgJ7FBn2@b8AuM2hZG?tNCi@b)FDks3(|pfA$`aYGJ;GXGsqm"
        "WgsdSO$PRLV93f}O71{&2L!OWq<OBIa`yhWP5Mn|hP$(1*MMBX~3={_?KuJ(ClnU*KGN3Fd8_I?9p+e{&R16)04nw8TF{lix"
        "fU2Ns=mb;;orD^oM(8Zm47Eb%pz}}%bOGvudZ1pY9~ywJLf4=nXapLCZb7%9yU;lF0GfoRplRqa^c0$do<sA{0`wYMg5E*P&"
        "?@v1`V4)6zCk~rb?6tg1^tC~U;x7~3dX{Cm<W?$DolgfVNRGE=7j}dAy^m|g~eehSQ?gv<zXdQ1y+MKVQp9!)`yK?6W9#4gs"
        "ov)*a3EeU0^rZ1NMUV!hWzn90Ui$VQ>T-1;@hia1xvXr@<L;7Mu&`!w29ZxCA}|AA`%_O1K)Xh3nx4xDjrGTi|o>dH4d{1z&"
        ">u-~o6Lz7CJTqwpAf7aoTv;D_)u`~;qbpTjTVMfeT;7G8!wz@OkR@OO9}-h{W{ZFm=f5j28B2nZQrLD&!ugd5>Q1Q9wSibx;"
        "~L>7@pln_-!1JOqG5Cg;*F+(g78^j)QLR=9y#1rvB{Ez^IiG(5%NHh|MBqAxuek2pgLGqA7qzEZNN|ED81yY05A*YZ=qzP$7"
        "+L2DA3%P{!BUg}X$S^XBj3M`s2gpNY8hL`uAuo_c<PGu;SwTJ`YshzG9r=a)L3U6u3XQ^{h$t$GhT=eRqxexmC=rx6ih+_vD"
        "WFtP>L@Lg9?B49g0etaqwG*lC|8s_${Xd23P3SYp{Phy3@QPYj7mdgqH<6LsDr2yR4J+qRf#%*sz;qhokg{x+EEu!-Kaj)0O"
        "}fQ7<ChM8#RuaL_I=1LCvA&QLj)-sAbd#)EeqLY8~|(wT%X76dH#nqN!*$G$)!DEr=FDi=!E6IkXa56|ITZMH`|`&=zPLv;*"
        "21?S}S3`=SHT!RRn_6gm!_gib?eqI1y&=pyuC^f7b=x&~d3K8<cdx1l@G7txo{m(hdhVf0P(9rS(lL-Y)K7X1Rfh+aZ3qd%g"
        "*pnsx&q5on428F?4NEj9jJBAy>j}gX*V;C4Yj1oo-qlMAO7-P&a));$?3&tJejq$?-VnQ*Im{?3ACJmE`$;A|64q-|$WteJA"
        "9i{=(glWTcV7f7Vm@Ake%qZqI=04^j<}qdtGmm+Vd58IcS;KtCY-0Xk0TzYDW64+=mJ`c|6~c;PrLb~XC9FDD8*6|y!CGSNu"
        "ufPvtQXb~8;A|XMq%Ty$=GykHnsp;j6H%a!&YPKu&1%j*mKwm*h|>U*lXAu*xT4~>_hBh>@)03>>KPd_7nCSb{)Hg-Nm7Bcp"
        "Mo=!*SvGal$wWoD5C@r;5|U>EldrmN+|{GtM37gY(A)<05dexFp<uTsE!%SBxvgmE&q~Cvj(Rt+)<cH?AKyh#SF;;l^<fagT"
        "A&aErLNxK-R5?g#D{ZX1u_ad<MGhUdZy;6?C~cv-v>UIVX-H^Q6aZShWcH@r9AA0Ld5z{lZ}@#*+n`~iFk{y4r0Ux#nRx8Tp"
        "?yYc<_Yxo=Z+xQ3gNBCL%JpK)S8UGpo9sdizO@IkF0-3-@;2{VS#0U(60zs9aO)wys5v&Q01UG^=!JiOJh$O@lQV5xZd_obS"
        "lu$u9L1-W}6WR$~gnq&`!VSV5!USQ4Fh^J*yd``fd?Bn8{tzJ|mPjJfh}=X$q8L${s6bRB>JW{H7DPLu3(=G4M+_o{6Jv?V#"
        "0+8{v4~hotRU7BPZL{+9mF2u0C9+Ti#Sf4B0eR~6W<V5iC>88#6Kj6ge8$lY$P5Mog_h$B`K3MN%|x+k`2j;<WAa43L=G*Vo"
        "AxQOj16nm~@m>MXD#AA+?b%lKM!4q*2mc(j@5#=>_REX@#^#S||M>Lu4G8Lgpazk%h@pWO=e0S%+*)wj?`{_mF+a0pu`p3^|"
        "#cLCz-^laG<B$S287<aTm5`7(KkJVw4xo+dvdFOuJrKaqcsw<r(=OQBFWD0~zV3WK6RQK#rpOexkBCyEEfj}lCYq$E)GQ*tR"
        "qlu}A1rJiz@(oX573{ZwBW0VJ!8On3YYsw1c3uS|{O+`_OR2r3sN~cOv<*8~^U8)Jyn(9RLp!!jRsZrEKYC1KKT1-7gt)Vth"
        "Td1AXUg{uqlsZm*M4h89Qr}ZQQ`f0~Sr8Ti3yp<`h0Y?$qQIigqQ_#&V$0&f;>8lc62=nClFE|Ja)70jrIO_&OB2g^mP;&GS"
        "w>mzu}rbdu`IGIv#hafuxzuUSxKzytbDAZtkSH?tXix_td^{ftnRFStRbw?tjVmItc9#cSSwiTS({kTvtD8yWF2K4XPst!#`"
        ">CdmGvv@FB+iXXjB>(O^7B*lc%ZE^l9cad)gk_UK*1YMN6V((h6vYX%)13S`)2<)=RrayG46IdrW&lTcUlW{h<9}L)eIHY;1"
        "gNqHHp3Dr`Dzrfjxsu53PRL2Qw1iEJ5c1#E}eD%ei4HM4cH^|4)N8)KVbd&;)J_MUBxZG&x>9m`H-=VGU`OR+1mYqA@$Td_N"
        "_d$9+whqEWJr?cm?A7-y$uV-&&?_}?1A7a1F{*Zl^{T2HP`#1LA91sVAgT}$fA<7}kp~|7hVa8$4;m+a55y}zEk;akBafqXw"
        "qmHAAql2T5V~FE6$3u=ej#nJ39N#&%I1x?~Cp)JArv#@0rv|4Xrxm9&rx#}+XC!A5XBOuH&ZC?)oQ<6AoR>HUId5@Ja6aW+<"
        "XqwW#<|6XaFMv!xdgZ*xD>cFxs151xm>t>xR_kgTq#^RT*X{vT=iVdTo<@5bB%D_<C^Ar!S$BwGuI|J;Kp;)xcRunxaGMuxD"
        "C0jxShFuxS8D1+$r3-+=sZ!x$C)GxG!=KaF24|=YGt+z`e}<m3xZ^;UV#G@(A%Tc$9f`c+7b0c|3Uhc_Mfcd9rv8@*L-><!R"
        "#S<hjf<!ZXe@!}F5oJ<nI3Enb9|%*)A3=auGF;nm|c=XK=u;tk}D;!WYr<vqk(!F!6gmA9LBkavuCl6Q{x4eux3b>3Y*JRcj"
        "M0G}kEBA+&&DW5%`2VVeRBwrF=HeWGcIp0aXR=#e&LB27*hkVcYmiRvNZSq6>M1Br_A$|tG3cnt|1-}!&H$Rg<mVZBg0e>lf"
        "4gVSb4*q`r8~peApYSj8uk!!o-x0tG&;<AeBn6ZNbOg)<90j}tf&^j&(ggAaN(E{J&Ioi0To$+?@Ic_Hz-xhz0_%c6kRZq*C"
        "?qH?s4A#0XeH<(=qng1m>`%bSR`03cv7%Uut)H^;2ptf!Fj=D!S8~9g|I?2A$}oAA!Q+5AqydAAs?X-p?IMTp@TwYLMMe<g?"
        "fap3*8l(7J4bPBJ@LOhmNDO(FN%Yx+>j(ZcTTk`_aScN%S0g3B8KmNbjIurjODm=yUWX`WpSWFiMyz%quJ|tSGD_Y%c61>?0"
        "f^950+DTr6B6+#uX8+$TID{6KhC_>J&q;a?&s5vmBUh`5NNh^~l*h_i^VNSH{XNVZ6cNR>#VNT<kv$W4)lBF{zMi+mILD~c0"
        "k6BQDb7F829615fe5DgTK5#29(K=ioiNzpdZUeRIE`=U=p--xb>{uV=vv54`DNr|b58Hm}4xrqgcMT@106^b1fs~2k%>lGUo"
        "yDv5?wj{PDwk3`cr-=)SGsM-zjl}K5J;j;gvEmuxMdB6Wr^P$O2gGlQPl?ZqFN^;W-<2Rra7l<tC`jl?SV*`?_(?=aq(~G<9"
        "FwS*Xp`ub7?F4&F(>g>;;Y2ABwmt3Qdm+>QcKcY(pl11GF&oQGGFqjWSwNIWUu6i<O9iPlJ6wHNp4FKq&THSr4*!eq%5UerS"
        "?fhNu^00kSdcpC3RlvveYf9DXEuIt5O>bm_cRmF{Bu(3?qge!;2BZNMPhJ4l_<LS{OZyVa5Z-9OE718)HYBD9tS`Caol`FKs"
        "RDE*&HtC!HyMNV;0ONxED5y7aj8tn^#yZ_+z51Q{+FF&QNpeHj}W4;iLRyiB&tVVM&$%`!bQ!!i$Kp2@tI`5_C*Qe^pLrDWA"
        ")jb$BVePqLAlV$T|kI9~rJuf>TJ0?3VyD0lvc1sQ`$1W!<ry!>*XC>z*7bF)amnByscS5d3?vmUMxk<Sfa;tJ1@+f&$c|mzu"
        "c`bPhc~^OV`55^O`9t#6^3C!+@+0yS@-O69<Tn%$1y%(?1z81c1q+2e3IPhS3Rwyz3MUj=6?zp$6{ZwkDtuJ<t%y-%R}@iHP"
        "}EbjQS?*{QA||KQ#_`4O0h%nisBu`CyGmo-xPP1$V$9QQcCJdrb^CA`;?-UGL#M})hM+n^(u`jO(`uXeNx&|#wl|uizzEB8!"
        "Fo?`zVJirzsy)u2ep&+^syUJfS?V{6YDb3Py!pMN~ye#X!YQ#YZJvB~|5sN~OwKm2Q<0l}VL(m5(aFRk5m^s$!}tsz#~~s=l"
        "g`s_Cl5sx_)Ds(q?ARi{;7seV!2RwJqLsxj0w)Xddf)dJPx)pFF1s-0BpP#aXcr#7dythTO>QfE^aR##LvP`6k2QIAmHuU@Q"
        "Pt=^*Er+!O)M*X$=SM^;DiiUuOtcH$;m4=5#h(@wTp+<$qS&bfz8yZs@iyCVh+nOXzK22#&Elo>Jcg<kUB+UZNa?LZE-I_Nv"
        "r!*He*EF}aNLqYaGFsYNR$3lfAzCR~2ec}+nzVYgZfZ?yz1I4s4YaA+LfZ1$dfIl{KH3r5>Dq_1Yqig54`|=jp4DE~-q6A5a"
        "OjBZsOp&Nxab7x#Ovhg9M@^o>Czd|nbKL*`J%I<OVJh7mDAPJwbS*{jnvK1EzzyhJ+FIJcU<?m?g!o9dU!n^J%*l^o~53LUZ"
        "`HGUXfmnUaQ_^y*qldddqs7`dED~eMx-{eG7ee{Sf^W{e$||`mOqx_3!A<>M!eW8ek2$3?vOS3@i-X4MGf34T=nE4B89^4DK"
        "2{GgvkFZHPDIF_bpcHncYMGK?@xH!Lx%H|#LHW;kK^((tq4juFL3&`80^z{tU9pHZw)uF-L$Ge$i|H;rbD-WvThMjLY&OBky"
        "gTNt|=hZ?6E7aP|aw;K-{-#4B&{%pK$LNO6CQ7|zyaWe5Yi8skNsW53W=`*=)GHbGI^2-!&%4;fPs$*(vy4N(?G~4u;X`^Y6"
        ">8R<9>08rvGmIIRnUtB9nYEd>S)^H}S*clrS(n)jvuU#>v!CW@b1ri!b1idgb8quV^Gx%j=BLfO%}32=%-@=CSYR!<Ef^L$7"
        "Pc09Eut-QERI{8vFNoJvv_K;V)5IOV99SOXK7&RXz6d6U|C>UW!Y+Z#d6$o-tx2Mt`&=wh?R<!nU$MWsMUU}604I|7pz9Crm"
        "dE&)~zwt+}6_8I@Wg9e%5i;dDa!yE!LN<?^(aF{%pN#!(t<1qiSPr<6#qKlWudwropD$=BCXPn`N8dwgg*#TX|bUTW8xK+hp"
        "4!+gjTW+acR2+c&m9?J#ycb~1K)b`Ey_b_sTccGY(0?5^2O+P$*-ZjZ9(vS--q*xT9r*~i-#*jL$~vmdmduwS(Q?tpUObYM8"
        ">IM_SvbBK2+bf|V{cev&->G0a&ha<+3+fl|*&(YB_z%j}3pku9Lr{l2WwBuXHO((n)zmtNKk&~-ah*O%=VW$SCZl_yLvrel{"
        "f1Rn$BF?JL7S3MIQO-HeWzNmc1J3uI7o5Mjpj<dz7%sXl4lV&MNiIb$buJfNZn!*lS$5fSCA-pHRb0(oJzXPRvt7$vn_UN7@"
        "4GIze&2)M!@WmlkNzH~J<L6+drJ14+S9#fY|q@Dk9&69Xl~+enr=33es1w@g>EO@I^2fcX58MpZMl=(>F%oT7Vh5e(e8QfmG"
        "0-<uendTFS&1e5Ih7ulswElJUk*jay-gCT0O3MOnSWWSog$x3V14dntFP8MtEj>mV35(UiF;xeB-&{h4&KhQt~qM^7M-I%JH"
        "i3YV*40HRbiz>z6mtTgY3*+rr!1JH|WTyW0D__ptYj_p<jNAF7Y2kA{zp&pw|-pCX@npDv$UK65^w_Ck9(_A>VB?RDDA+`E5"
        "o>E1JY`}f}8ySVp<FV2_WSJBth*V8x3H_x}qx7~NxcgA<w_pcv|pSYivpS@pzUy5Ie-)X;Izk7Z!{l4$R?Bm;~u+Ma#$G)h2"
        "dHbsNo!>XS@A1CXecS#te@TBGe@B0&|9<~c|FixB{uBPM{Wk)L0rUX10ILAsfP{defRh0|0e1pk1bhud2l56g1eykV21W<w2"
        "i633295^K27U^Hf;fX@f((Q91ce7>2UP~O2Mq^34q6S`VX`q9Ons&cGnARhEN8YcuQR8aE6nX+TCilWUa)g;NN{FwS#WFc_2"
        "B8?mEi3VT8LDLUWiLbXh>E_dC0ktp^(QRt0B9g?4i=32BCXG!$WgIt3uC*-Uxjf`Y8+!;|h}tGYRtuiw-LYI}vs<Y%J_W*w="
        "7OIDfcuxMld>@PzQ<@P_cd@bU0h;TsX82$2ZQ2>Xbji2V`AB3dG@MNCJmMC?SeM@mN;M!H2tM&?D<L|%xz75O~!YZNAmKT0L"
        "aD#|Y^DXJu@F=`-cGU{#ARy1q0WVBwiOLTa2PIOgtXY|eJXVG6{FfsfwDlt|u`(lz~4#%90xe_xK^FC%fmMvB~)-cvRHY&Ct"
        "wl=mq_D<|V?9Vu2oJgEzoI_l2Tt-}ZTzlL|+-%%hJSv_qUOC<}-Y-5m{z!aN{MGnJ@hkDW37iSC2_^|%32_NU2@MJT2@?r#6"
        "Sfjr6QvRj65SG`5(^UR5_=NwCB91BOrj)7B<Ur&CPgIWC7np>O1hJ@khGCZP8LhnNp?;SPtHxQNxqnTCwU=xJ%yAamZFp5oD"
        "!arn^Kd~m2xL#A!Q?#oGPBGo9dbxk(!rUo7$avFZEUGuQY0!WSV}OTUvBlVcN;G-n0j4OKE@hv+bAOZ@k}Yf874!{f+wv_D}"
        "6!NeAg%=?du<>3-?S>80r{=|kyH)7LW483Gw<8Fm@WjLeM6jLwX)jQNb8nWRjyOx;Y^%*f1w%=*mU%!$l*ncG<$S#nusS$ng"
        "RvW{dmXANaN&05RGWD90%WIJSsWM^krXLn`a&3={rJBKxgkz<tOl@p(HDCca>V9w*5Pr0aEfn2p*``qB%?A+?yuH3u1uXBIr"
        "(ekA8O!B<*67vq{HRlcGJ<a=)kIkp&YvnuThv(<#*X8%-PvpPL-znfKP%N-4@Gsb3P+rhcaI4^D!A2pqP^!?V(5o=Mu%xi5@"
        "Ot6X!Y>DK2ZRr3A8<Jkd7$vXsRNe}OdVJ~2p{A-sCv-uV93FogC`F59K3(<?ZNFLt|G-EtD=CS^rFh53q^N|UKMQ>vlYu0n-"
        "}{PrxqVCK3{yRc%gXn5X&LyLnepz9!frR^w7COqle}Xt(Q<sq)LoSyi1ZwN=w>GMoV6ltRJQvmO5;F*!ytO;iHG!4v!w5KfH"
        "c~dW3Pr_=wMu<Riz9oI7&!$jc*}rL3hgrKY96rKzQ5r5&ZWOJ9|49c4Qzchusj|IzfLl}9fgy?1o!==L$LV@k(tjxmpAAFDm"
        "qdu;O9%5nHO|8e!>j>jX87angoe&zVg@wGBsnMj##nR{7WSxH$-*+|**vY+MDaz?pnxo>%Dd3kwf`Q7q2<$o)<DwHa0D}pO>"
        "E9xrxE2b(wR-!BEl{%GsDq|}TRW?_SR6eg<ucB5-SD97$Rqd~;tm>*7uX<Mvs`;wbsvWB%st;5*Ru5J`t^QU+s*$WQuGw3YQ"
        "d3sbS#!5$sb=Q{&k5BN4kyA-6rMPJV(`S%6W?k{wUV{QwZ64!wH37&YsYKf)qy(xI*mH#x~RIMx~96}y61K4^{n->^%nJk^;"
        "z{N>ig=a>OY>uo)kH$chd7@;>lwt&!4<~^3BQZQ#_|sPdT27ICb#UnNvfjo}XH8U~Q0Xuxtoy$Zn`>=x>;ASUZhBEq>bQw9o"
        "0((-o(?PTxPh+=w&^HEK7yHO4oVHnun3ZhYOieTL_Z+8L)aQD=(JG@rR~=H;2+XF1L)owYj~cDC?r<Js$HpPgNAVr`OZvT9;"
        "B<u;vay4v)#>3cJ!S-RPxIj}jqxvqJj`Em2t7E%kN#jM4@C99>jrN3pS<x4BERjSprbzf^{>xtI>*6G$SZNxUIHq$o$w#>HL"
        "w*I!6wlC*M=NRYA&IO#yI#+jY;N0VL-`Xkd((M-QLG3y1C)=;K&$j<K&vIVwy!H8z^ZDmbpTB<o`T5Nb_724kyN>XVgB?vBH"
        "#!zN{&aG8s&zVd#&jO;JlA=<bLj%OAaFtZg8PNU3uPBBUU+a}^&;k?=taYez8BLk)?DnnICJr97r9Hi%d(5vmDknKb-n9(*J"
        "d|Iw{o{*cU1SG?zZl+?xh~kBiN(U<JptkQ_<7i^RVaBCBh}iOJ<h>F6CT0b!qU@vr8Mj?7hmp4!u#mCB1FEw|n3A!F@t~dVS"
        "t~X?<0Fy?xVtU;8Qjvi(;5A^nB@XZvsTFZOR==DVzQ+5K|T<?_qjmmgmKJU|>^3|I^>2l59R2Zje;4*a>ob4Bxt+m*yCWmme"
        "cOkVkXm3WnL)#7UK)q<;Mu8v$?yt+NeH>f@6F_=79Ie2OC(csr>lxuR=Y_5f0E4tQlZS308b@)2{y216m*E6oyUB7aD?)t_M"
        "$B@d9^HAK-(V+`N6GI<|3B!zGi{aqm!r`Xj(c#x4U_@v{f5c}beWZ5e%E;Wv<_(S;syAG2#NRl6qwB`Q8*8KFQQ1+O(eTmY("
        "YDb$qwjB`Z;IVCxfyUX_vY!FBR3as?%Wc%rF+Z!R{E{lTUTz)-P#=E8dD$JGnO<~F?MNedhGjc*4v7=9dF0nK6?AY?TOo;?~"
        "v}u-m$q8ap%yT_B;3Ptlq`lmAY$jH{|YtyDfLe?!LQ+z9)9i^j^@t{Cj8b-Msf^93B@LHyZaJ&mC_Z9~pmjAKa(kH@xq6Kl^"
        "^e{o(tI_jex%JurCS`ylJVsRu(379Q+O2u|ov_)cU^oSGP#SeV$E6q+=c^qb6{Y?vILT%6o}NPlSfaNon6ho>Ljc=&n>ni8H"
        "eo(h=Cn>sUfb86`k@<{BF=_BT&!bi=IZa;cIjh&X9wwMl`E}A|!eQ)~13}HrQ#&#xh=EzLv%;e14W9nnY$BvKV9+y4tc|7y@"
        "=M(lPYERsrq&%s9GVtWtldY$`Pj#O9Jk5N1>gn*)#aS>bJZn4~I9o8=JbQa~c@8(nn6sXXm^(bzIX5}?<r&K}rDx915}s8&>"
        "wEU}*{|n3&$XX>KhJo6>iO{VS1+I!A}>r|Fkc*a(e~orix2a}dAWJ}`I!0R^F8yA=ht6yzSMl_`7-@w{mY@3iwn?#$b#ttbK"
        "&4Z+rs$5r$zFj!lL71{9?so-{S1z?^nF9bYJ<t%6`@O>gKC=uQ9KsUR%G8e0}8g#n+Es|9HdkM&pg=oBeO<-weHZwFEDTEtx"
        "NcE*)CxSejh=`j+-q^{w06)VH;7uf1J(2fY)0XZ9}SUGcl~?<U@TeNTI@`rhq*+WWfq*WWKL!^>jJ=F4HrCCi=5Q_J61*jF@"
        "GJXg|JPOXfrEUltfrB<z1qgIcu_N+c$-Tc7wLHC32hujZMA8vnG{Yd;M|Iz7V!pEwQS3b^v-1#K@$@Ek3r{Yf?pB{et{+a!="
        "#%Hh3nV(O8zWMpx8g5Ny&3-Lztzzx++Vi#TFZ3@aUxL3Bf9d%0@XPnF9A7oRdVkIO+W2+s>&iFcH~DW)-x9yod>j0>@E!Ut_"
        "TBP(#P`zg-QS;l|Mi3Khry44AB8{8{dn->>rb|y>OZ}HX8vsadF$uOI&ocL-FZEE{lxn9^;a9H4ap6gjhKzHjsA^i8{3=0o2"
        "Hwgn};{MHfJ_BfARg&{}u4-z_0dSlfS<G=J>7kd++bu-_5`8{r<GYvZcD^v6ZoPdh6EK${*4n#XqipQvcNd8Ts?}FYd4GU&p"
        "^me^30q{`d7ZdYiFrw;jJ-wS9GaVF%uk+_Bk-*{RqW*qPr2yW+c6yHUGkyZyT_c6a~%R{{V){&~*M0^phffb9eTCu#wZ2myf"
        "V^Zx*?qMc(d98o0z000SaNLh0L04^f{04^f|c%?sf001BWNkl<ZcwX$i*^(qzlBTD&`xX%yxdNyzbXU)eOt*|sMz~z?spb**"
        "9DE@1z9}-oi{S{bn$wNKlE{qk#dgZ~>pAY`o)MAAMAcLQFs+XEM1(KqX2<lX{`%{$$$$Dk?naw!w%KNzZMI*MC8MR<y@t;_>"
        "SVBF9Lyj6Ez&Xde~h^eiGHKU!4m8Br_}oJdw!dZyyi1M-|YCgv(1L(^J$oEw%KNz?Kfv*YNLXylMNOEvJiBQ{*Umy)I4tU$3"
        ")Nl{9tUh*)DAk$Yz^uw%KO;%^AqonB)qn(!|lK5RNI_@<=Q_g<PO#{5m|2b1*jBpV;PrY_{2En{Bq=pizEIgo=%$Sweso&O$"
        "6<T5<}}j+Qto<{{gRkj?g|vpFD}ZMNBFo9#Delq(gC1)dnDQY1)O0La8Kiw24&o>`3A2K_rZhH;-`7d6w_e$zGwWV6jS+ibJ"
        "_=1sws%9c*@KNTxSMQSm08UsS+zk2{dn{Bqwv^gM~ZMNBFo9#Dej)V;%usWe#F);IDCJ0$T$pTvD-It?{Nn+zz+VD_WbGF$&"
        "!{&f&w%KNzZMNT_4VDv+CB0>%qhboeM$>;|DdaK&vVe*S9Rn~+MjOV=I&GmdN;cb{#^!)*w%KNzZMI*fC6M-q!TP@U04q%`%"
        "QF2QbgazG`o6QFt!?BvLvLx8S(Rma-qmtxS)N#$^1R;a_TcZ8WoFsZ>U3e-eQ*2yUccuxe8xDA`rN9j^zUfr|4z)(>{of-XZ"
        "t*x1G3p>n{Bq)ewEgBor14C_pOeAsBK#XOE$LF^tCOD#1=(ii{-*Hi2K86W5;tE`(OUYH`aA#ZEMzs$EGvuy3uM&>|fq?)|S"
        "~Z03#UVCkBChKE^RjA3ZoU8-V35#n5K^&DtE0%{JR?v(5IaGy<cDh(#-kLO*40*4%w-SIfelKfARTw+p*kn^mP*?mT{L8?(c"
        "~f4V>=BZwNUx1mq0Dsvk%vm$p?j9`r53$%=2tgh>0AQ%I}_&7#gv)N_~HV0(0%{JR?v;8V921o>EF<@G+*Y^B*X16zHS@X3O"
        "sac+Q6|!puoE>$@n%1mt%<396t@Dy&3YmYj)^ZyYN|a_r;ibm_gqfNDH^>~%B|w}0=yyYJd6LaaX0sh_4#;MkZMNBF`%PL_m"
        "<^rTt~Tpi51ht+FdLlrwc1n$Wvm%9+cu5u>w^L_l_1l?y0o`(vW@cl7=RH3mSy>yJg>8Tp3MQ-Y_rWa+ibr|BPb$BqHKu~EN"
        "!=2YnsA-_|B|KYRl8n^2EvhsRhFS=mW*S`~Q9r@t&~jP}g>7T5J2>(mb=GNUR@s5|+gxPmIrqKk(J!=T0BRYs=>D%-POu4#;"
        "MkZMNBF`&Akx%gcc1$n6?id$z7Dp+*_HBKvmG-@A5DFt@qBk>rKuURq{jSy+yYf0kR4q}FclEj`sK6^Km<{9WrDvP)9GDE^>"
        "nzsj>d+vnOGkp04K{6Lh@^>m^!7$n+hKHJ0d*G|toWo{BdoOA)5{>gLBKWnznu<6D6ImU&F9b5ms9%q~FFKKc{(QCOsa!s()"
        "W1g2b44rji<PVmnxd{D9l9?r))qP8=qxC9N5+mi7Rh6yQxn-0jhtZm@v%W(J7O*U}VN9)US_N*KY9Z~i81zLo|JX<nxogqRW"
        "H0!<86=x+Vsk+D3pRqWA<b+|6NwoLCLc7J%~DI$!oA;ZttxUWY5N{~%cQ@<KL=~N*7Dq64_CDxJS#+bI!$uH@<TuBzcnHxP4"
        "sU$mC>`ig4g!pb+nRCw0>gy_iT??LaD_679I8FW3&%4?2whm(ug*q5#llzH#|PDL0xWGY*5qJ#rHXTKLT$yFvK&%BY#&n*_`"
        "6f_7^nDii&EKkUaFrQq3I23W*BkM{&gPb7Nta6vj>%gDDith|l;3YW#4;0??)eH5n5tvr<2FT&8qOVw16ydcEvIXKeBu-de{"
        "$+ibz+fb17-1VSP^Sf?Nf=Rn$Jg4GGgo?ovOi1l@C^?s*}uUgRZU09Km+qKs9gLn`*E!#zI{Wu0#|6qCM8DPT3o#qPY1~z4>"
        "Sf|$3hvONH9ZfO7fFK(KhuI!B1+f#vl7{+A=dSa4e7QStX-$qnfRa6fl1nmb&(S8qRim<^M*{YTA0=QpdA_(adcU~&#Q*l^W"
        "%2oRiP<>M@|*21ZxOctjK|?JV4B)PvC?G%!hQ9ZKLfM<N^B0ue!<4(yIB;1<UKI!!+bWe9fX9{_j?6rd1|&;FYJ1=u~#py?A"
        "eW3xiEY8-mFIOu=kd2oJ-xBy??j2ciVgGI{(99ow7={dNyNi<T#^1nvH^p(IQkI$+WXQY#jkK$@-Cp@{x==YzU5|d1*$mnLx"
        "|L_@9u|paL$fBT!65Ssy-9iXr{y`SEqrNAX-(7vb+@{yxLcqr|!7GTUsk&Gx6UIUxH58(Z<={+%V}`Z!XV)`mV<hi1+&*gyQ"
        "6KiHx~xX|?XsxVtDK+qhuU-IuB<!Ki_q{SP^K1&CyveZ_KQrkYIuznb=9cT^rQ6!YBs-imMv7Jh2(;#EE2Q36SvI#NxF;wx4"
        "e{zh>JVQ?@C4-PrTS*}nr#3)F=I<b<AY~6drsyCIdOeRBCGZ49l=t&Tj!o}pz5bg=o_`#=Jlkxu%{JT5wmBgCMcZI`(pi~~("
        "z{tLmbO?dEGP0Bdh6THzItO)q}Hzhx%g?!wkS~7qun2B>q9UAp8;fxz^uv=E3Q_SWVxdw1Z3l2ZSPt=lsS79GfS00A-MAU$R"
        "i`Dcr37(%}o`SQ2w1(LLQ}MO@cND(n7nv-i*M>OV6W+Sb86VXh*pG^DZALI`R{dHeTo5U;e0T?{sK=rb0W8BYs{O$~@a_v&}"
        "Z!&$Bro`vn`@XpyA~xYmoxZf@3gdu_H@vc0A@cCNL<-^DE&onl%PAYiCSC$?j>hssi^0xAM7DO%@+RHhl4>p_E;zTl0GX=;V"
        "aW2tpRYKh3+E{GUWoEVTzQJvX7G__!evz1y8^7O#tm^yLz@)6T{R`pQqWg{dLuO*a1yTOMlJMQ`6<B&MdPvN!J!C;A6YYER!"
        "?~@!mH$xzpCYCTWMmDo(W}9uc*?z9g0ogCy_WRmu>ukTPr6RrEZfseVzR7m2NZp4N73$8qrcp;^o)fN_wc}vhrne@L_=R$XZ"
        "cRtUM$3xQxk*W8Nfx>-kK1sr4V~9ak+I|71HWvx#|%=wmmJ~t^9b_D|HRiLI8uBid`hLrERePw)ruwRz#)^C(n*w3;nzpnAc"
        "b%RG;{i>_ht=+&e{04lt3(S)d>GCddOy*ZMNBF`%IeyvR|-)iEN%dv!OXy+xE8IHP*CuBJrzyC_-509hF(8&6SNE<crSBhRw"
        "ey?a=mmJ$$0PTv(Q-3JjX2vAzeH33@*QLIy9j4WK8D4M``Yj7>UrS<XDNpKf$24g<ljcg)6Sh~bEAMJW+)w;$8q(NBUkbx-<"
        "donGe>B=H)=fa)>3L^LmhvKUmy>l*_#uJw_}Hrs5o%{JT5wmBgC1sj@R`=;~KQC<jHsYkQA_Yzo=W@c%r-!(!?GS?w(yu3v("
        "X4fXxCzV-Qsi;K>(qn+s25OxXk=TgJsKkau1{}5r2v0MA>|_s(Q#l4ppqB*B=)7I<!$2dk7%+J$(i<vb^^t4&F<sfHRQ{Mf#"
        "Pgd5)bSV`eLF8rf{-nX{8+NSMB1juKih1x%{JT9HV0(CWP@mrK3LE^oEn>@IO7Pu23;xFyK?e(0#_+9>k_)^POl_5m|C3EHZ"
        ">n3;$3$1=)obI?O|h<-Bj##I_FMT=z-BLXV)<*Qa)h9EiZzk&$Ve__SnBKjTHcj8aady1!SnA&o<j^v(5H#n**|6u&HZKieq"
        "Q02{O<xEXG<2v!(%=c|g`f=Kn-7Det=D9cJl+kJ)r|$}|}BYZOTNQ*E(HV}#q|x@3C22>%~Dil;2j-t)&8j9orHWFWIHfPUh"
        "k>4@hJ+u3HDZMILgIUxImTilByVx^HbF5WK_{p;8V=h6j^lDP~5-IYEDkq$eQ-ly~79ySjkqA=-fPnr077o(Amh*^>vqlb0I"
        ")kM)t$Q7Yqm6XGOKQ;o1l5vso{*HKh6TqiEMp^!p0G{A(^61S3L6_`-_a(rmX(R@e(;zPX8!qE)v&}Z!Y#+BdAp3>e`QVN~0"
        "H1uP4>?BuSB=I|FaWyYG8wL3_0v$V__=er@@c!ARB$Hls<D$kg2)51@B?99fpO%PsrdZhPl3X37-JRXGd|@Ji3<c|39OJ7;}"
        "Ow1MlEq1fU46`O4HFwSkH)u3lZR-TJoH2w%KNz?PPO6_6s(Gt@Idig^h6xh(sWUoioDDh9dev@*^NNSSI8v1a(jG!oti%x5r"
        "Crvz<u!kJ+?aaU8P{u;t+~eRA{^A+(w*C=m|O(LVhVpff|x#O40I{3*ng9?CEuRo5Fe|MSPoKrGrc=$yrYXPa%d*?yYM0ogC"
        "vm|6KKsXM5+f50y~C*U(IdKyw)24WA6&JEptLU_<3n}f1P?J3y_m5Rd<cm**L1e*l9PjLEGo(z*LEtR<Ir$0(-j9`oK4&69H"
        "@;;P4`8}mde*eHD$k}B{_R?ly;Mr!IZML6gq2LkH;_x^`RqlyRJMpIGsLJW}a_JBB;!lak(?26R`m=iU9{8+_5aW2bL0<FX_"
        "$ABv)6Uk!riDG{U`_sbaZIQ0{^92wyBforP%1i|&kyaPBYpA=PNOYqQb*RAbH*?a!p=*TAH}_5gTSxQPAlfq*zyv%4;Js2sM"
        "RI)dkuY$*B}bQ`e>uG^BswQ5_X+%uyp-S#yb#*Y1lifUSp2*FO@;ng*$mn(L2-g;`2wp*QMj%YiV>0kykm}hn{nPUcS%izg@"
        "J}E!+e;22CIjH^u4qLFM-J7)q^@SPAdr=PkVF@jh~aTz~%Y(}db(*6I6CZ3q$~&Z`7R3|z@$@3H@PEVp}5>o&cHm*)58$>RG"
        "y<Uf4iR6O3xlx2DsUt-w)w{sWlM>zEr@lZ76Dr(V9RuSLtA^Ry5gCMwa@$#SPr^A;z_ivZiEl?@qX?|?ene9(#;c7qW@K0+}"
        "Yx;wG;A4k#dc|?zN2t!Q9;2)Hl*|3Wemi}W4?pDOkDmCjbG3o<@AP>5a-wv&#eMX#`|t8x4QGBacW34^@U+P)>mH6bf7^GVt"
        "P)haDQhrb7{A&LmiA`Z=yMHm&aUu|wvvBvQD*uwQG!8o43yf!e7qiz?!gP{zdX6FhZYV3n2pA|XojCU)R?*G!;q6Sw=B!U{6"
        "&t9>JFV@96W59&dSLwKKMQnk<jq$zPB=uWh5^@9W|t4xvxO@;Y6NyzZ1D!VIdzkn90VXZHw;+!o)dGAruLTh_Vz@i`S98TCx"
        ")l$GsDoit`2G*Mn;m-_@^x7B<e?;hN(|o)+N43o9PaFC85_ZftSGSHKcZ!{mCM%&%!A(Ch3##E;Dr;o7(~h@{_q?Q7J~Xesw"
        "!NMPuL?YN)Lg66nd0yhjTxnmf8`W)T*tmmN%qmSa7#Kw&e&A%20;2bdpF5zXDw_v>QVsi74vyAsK0lheH;ZazfUN8;xr;aNA"
        "KC!M%HK;tzGaE8=@LKD}){;E6qDZW14|;zRKc5rfO#}%OC%V0Tab4On=`1TtN9&SIlOyWR40_wHZtZ>DSlcI-lq*Zp!s?!TZ"
        "?p;xwZ1(IH9UNqdLHNTCEmV36Re|ty5OT73|}{Bmh7VRQgd@S*w8gr1O&7U*LY|<YrERUzLT%vcn@`NtJO;XT_1KjXUwA=`q"
        "sAloh_DY`7`8~5fDZvP%~#an#63Ga{m14Y1CEt;Wg1$@!oOj0_RWbsrT8ld07RY<=@%Yvlf;=FZw(e9}F@r-U!6sKIqB~zAy"
        "fM8tj6&`o=Ms-jAk{qkBn@`^41uTn5PJ$@a%}_-1>`xH=Tc99@t1xUT#$(F%Shgc|JiQU6eDAXEDF0Ci=uZ%h(Nk1pc=PeMt"
        "o0kZF%`)<=!<8~em`1AF9{6Yj2KJ_uE1!$d5_Ek@`&d*!)b<;<lBb5S)cE{(RIKA=srsf>&_?;XKnjU{BS%xR6lgdv>JV@yv"
        "g`55;Rv9)IZaVlUY%+WhxqJd4IZZ7WQyeGKIVm_Eg)WW<9{j66c7{E*a2~h3sH_{iP#VdkGM}ka4IxW{DziMzt;|dRF2PYz>"
        "BE6l=yb)w*d2>92_u5c@-UEFu}Wy=j~k@U4<m^b<;CDCWW^y^ax!$t047`9)HDP-iQ53j9^UxEVi#oG@IPh`Ix;P~X@JG&1v"
        "DdG@L->g8UDIV*Xwwb`9^hgB&=E8Z3OwAP#h7lcw-;Y7T;)iEuqzU0O%z_HB%gex}f}a!Qu1k=FdC7q1{da{=+uSD1F0oWCi"
        "Jy_|5oUemqn2d*U(E_tmHKrXN1~#vBJMoj(#363DboZ*|>RQlM{4$dFmr9qiE5_VV`D+Gb~C+gUy)wqV98=c4WPo&Lk$y|GP"
        "Uwpis>ls>O@SDU@NH`_J6ee=VeHvPM%x7IpqK?#}HnidKgH3>AF(}?y>@13q|{G5+`9_Kz>U^bR<w3`=KcIaB`o7T45tqn~>"
        "&DWMyVVh-XKYsU}9LcNOXZHN{D;wIzeti4A{MBZ2W#wuupS8Q++IPF!+U8)3%Ix;VtrgWvdw;*Prt59nbao&CPDbmKT%ymM+"
        "je(QLQ0}ZFzQ{?T!-LS!c0>I@A&I9)BM{kDRrF>O{+`m8?Gk}JXw$Uz`}z}Ry;uzYeB(Y*u*2nAqH+SAe&Brh})~L1zt&z8@"
        "P`l_=`1`cr4Sd@!9@-c1lFu3!IRBH~b*?!<1hvR5o0Hd6K|6Jy}e~+%qZgo(5&d<Tv`R=vjRgoKW|P9euIm+?N%d6LfQ#P(A"
        "(M3J|pxPoFjQ<<a!#W1@aMIg`LO`sEK3x^NaAHlca^$zPWv40>)MGYSVVXxMZZ(-PAePZPZp3#T4(er0DNpip3=EW9{==J9*"
        "rR6;33Pe1eb=dtj~B5ZmJ7TKg4l+NiC8%EV%i*U22jF9OXWu>VyM1rS*VS#cM%yX==)GAofAbL0<&P9f!O{^ahAGDq24*x4?"
        "3XTY|bpPU(<t{TIryjD3LH`axYWUp=B@2sCn=~3==!gXe<##~1fG0G~e;+?*x^Uvf{LrGKycBwU?DxM_d!XX&>v38hWDgFAs"
        "2;<~^1<M~3F?*#*G_wxoY47MRp5O@B2PMQQN;K7e7)`*4a;J)#&Jlvo8z-_&4im)uRkv_opR1|Ofv(tAfplj70~O;_$!=?hk"
        "|r%(vyXI{K_$idm@-)ZH^=8mft$V*xJ|*R-}V1xR>+7`nTVkwXH2IwcG0}`|{OGd-2R{krOw(QZkqouEW<cDXcfEYqJhCs_p"
        "Fd_L*5xTfaTnecf9}P~%riet_WSga%AeV$WWSa-j>$b2a@!=sRdxCJngVyLSSXt2C3J89@5F-WKCvi(#<8d43CsZePB>wcr2"
        "FY-lR`rhKFKd-*a4AUCv~xA$vX<<IS~-P!fc#$LW&+h$|-_T7!$?MM6J-Mziv)f#iw42^YdW8E-VRjqt;;u@uFW+5O8emx>%"
        "L)Y2Rw$}8m9T>~SdP*{@ma9k0o2-ZJ-8<8J5diX?GuAuKEwe01tSTH~n@)G|0M1teD4dY7X+Kd24t)fec7oad0_J`PiJbt7>"
        "Kb|1{nT|i3gyVY`^!^6B(!V_xX4_3$;~Mjao?Hx+pt2MuAm0B@RA4oO}uB1o-GD-7e4k=4KGQssl4Fgdr$qH5c<HKjuk)oc{"
        "<VMJJ02PF2Da%_1NhioliwU1K4&}D9rQH`o0asUWce7R9$Adbxr4)m0)=f?m7alo}i0C);K)h4s^jM)Dm4J1uUO_R=w0_)`{"
        "{0Y@dbEGQEiE>Cjp=_O{t91dAqpXJgw4%~~xhd;aX&t~X2D-o3XhPb|$#l{g9Tm<fpk?CQowV<eHIAOq;%5fLDedWe<gyc>?"
        "sFQ{;li^_X|Na6ahA%q3U4I)*2u0SXqAJ^z(D=jSMXns?DXy=@iaNB(PY5&dGd6E#3<9J{BozjC)q`3#wXIbB12_vXNFz)A>"
        ")!-%LSSsY#1Vquvoo`IOwj7mt9IuR@tNThv<<9bQ#a*U3$MtaJ?VM1*v*Vb2enfuHX&Bj=L-~~Xmg(4A-Ry0>s%)93R_{7%_"
        "gkx~+`hbhVJ~l&mT8`shz+(bGrL-utq9<}LTcHPM9b`O0PUe9=)>;0@0QiV#=@)}D{GWQwKiI(<L|gX$*j13N7UF0e(@Y~<_"
        "X|5=zXNjOTbDXJzAP_jT1{L`weC#=w9I75twgMvrUoNKmOY*8#}XQX?Dd_GJvd`Ov&TbmDx9M&5D)Tt1GkX^2VCOjUg>3x7n"
        "Gk2sZn~##L!WI@+Nf?9lYKt!vwLz5H5-FB&@=Ixksb@jHP)j$JFBU6Cc06{Tef$t(ZP?Z<5+#-XnVHb&N+p9fCk^V=I=Rih`"
        "U9WpJQS06Z2ZJ4<_ZQh8hm1EH72ej>+^5LVn%6U5dU(~qvQOYLf_n|%L?6`!WhD39U=&)9%6i!vXV%ho_xSdLR(>=!#IZs@V"
        "Rfmbc$s*7(wdhlitL$M)%}+4_W3dtu_gy?kU?eyyc-ku+MLyB5^m^t7Kaf$J1)lQFlNe}naF-E8J|%w&-qwf4vZC2)QCeMtH"
        "uVZE7+5XtK|)zF)eT9BGEH(zDPIz>ak9iQ@OO(KqyH}M9H2r3PekaCZ#c&ja{Slnxrk^Md8Mo^<EnOK*tJ>TSe^`4QBu5rtI"
        "r{<N`}_TbhH~=+l#ESo3gY&{NXwR65^a}>&)Kb{X4L>-fEUC&M1`oK(siynKJ9q#-RycbXwxN2#A?Ad134`LI||kt8k(q%%2"
        "&*<76|Q)bt}J;heJ*77{PC2W7FA?T|A;vH#vz&y%tizae{!tuVa`51UUo0Ac2l(yyEiG7?-zmGPtb{lHc2Q|D@^^vrXgIM-6"
        "Zk52G0yU6OIJ>VnG?z58<iR<LC4>;X#(?UT^8YtVv@|M=s1tRuzmnr9^Rmrw*M@ze{U6qM_`D|l<c)7G!H)c!5w9*Q}?bVxc"
        "dpCEUh=EeyenFsMR=1QrYwP;K(!8*u$W#J7v><I}%LPGM&{k_ltGm$-U1wufgaQo4ogD*P?$A_$i!yh8&v>q!zs1@iv8(qxY"
        "wNwnNTow>t7Tzd+}zl!7b|<c@#AjxX7B&igxpt!Qxmq|njPN1xA9QfxTq}mk+iyx+kIzE+gpc!wM4<)s$7Xfwyhhx-zIin4z"
        "_FX9nPN>g0EEH%b7}^``UU1WS!9btQ)OsYBlt9MQMwCaa14lGk|aKQZ8%n$3K3fz%9#5`FZ?Gj=#@K=e+?(%Dse@d?fd1sG1"
        "F(mqcTr7}5-V(1|_qasNNtpTj_XJ@^(%6e<B>xu2EpKTO_Fd(+g{C{PNZ%aQgWfoZq%=YpSI`k%>Kcu0EbQ9t!FEGDCo+a5}"
        "^=k$^jLZ<H!#}Njfe`#lwp~)US{r(<%iM4!ud9Da?Lgv?JDNEu2MoZep(zdp27_Fjwm-_rV{+?%vRX9^_H;A&T+-dhe5^$Xx"
        "6J7b~B1;1+AO;VWjiQADWyIHxnLV%JmZyqJww6$<=o*wN4R*vL9c_^&_8<S}KUkTVRn8%WFea%81U2(Kv7za$8GGxy#9Bd;i"
        "LHy&(w8^(?AeWGMeZO6A4c2Ooox?rIU4K7M$HQaUi8eN1T^J{kSWx9U?${gyY@)^)DsqoipqEO)#LZ3tBlRzRHvR^;3+yb{d"
        "dfO{MtT=p8lrH5vbEwJ|neG(6A_sda?+hJE2qDD_s&~NW94fv_$;8upO}h_MtQw%h(FiAhcg}PoA0y!W4z$2S+Z3zwara|G*"
        "ub-6tnR>%(mFVT||G&FG8f)a-+uI3SJ~P0OgBTAb|ZuD;Ill1<^Da@ryv?5msS_V-^rvsY`gqB9%r%tX@zaHP`4{@w<JCr|9"
        "#Z)<C<w~odl=nLF;T_-eWXmZsvxo1FP7ToVZW^n(8Mx{I4p{|FVu`{E*i6Ee5BZ=r~8iD+o9G#;?`<9@G1aP#gO=VZhr9IoM"
        "?bU5&&u`3j?@Z+WZa3QD{=HQh!PQ!R=l=aWyScg&m7?9=+aZjvf*Qh4q2v~NMXmsdrMhoN1+Q&NLx|ZSbeXDZ5rZ+2rM(%U?"
        "GIKCot3%SW>Khx=s*Yz>X>G>ZMSNGikpUS(5KGL+jZqycxk5Ku<lyxn$bq+AT%Zfctr0J5<b7BoSsbC*eMxaPED!L!a)}2ZR"
        "*Qr`-@mWMbCRD&x52h+Do8pgjM36XyQYCr=J8>6Y7QnwBR1ZU!C~Tsb9HlraC5%v6MM+F&}!gpKdX#IC1AMEHooN@atm*EYd"
        "ut#_>+~Ts5%-O4DUL>GYV>tMdX67rGN-0N@|uPO00qmiC=(7E62aY;9FhSY59T0n(yc+I|@9(D%0A9c*78tZ6~K=)}yeq8t!"
        "9A9Yc6LgOamrAn{AUR>2Phkn`+j*;vHHq854omhR_SXEHcSlI3Q$`(atdD7YITeE^i)F~OadY_0ee1E@}gCQkVj^3v>q?zSF"
        "`o+T5MQ%%iIQSh6yj)0VaLPCzhy;YiHFySy`9dLE4UeI`sc#n|p|izwEM>*a)HiVjo6-mK^2rg+(se?rz(3C~rvFF0X=14%o"
        "}<T*vXecGrTo?{qF8Zdju5ah001BWNkl<Zo(C>Y)b~^892kCb0{y|P7zUNGR5}+z39LO>XM;A<DLZsbN^|Vl&C$=;i}N9Jpy"
        "P<wKcI9VbkPaMQoi!n2*V%Y_*3aMexIY1!$nr~!6#n?bIzk6FsYA(aX)@PxT7HKQy!CZ((mp0W@R_aYrD#Fd%0TLtBu*3d*@"
        ")bSv$f6(zQP{wr^^yyI!=20raXW^q6P44>Av2Pp>p4)(#|XpgPV`Nv%_$lY`EyRM&+Dqu}%OyCA2bD}z)?;^;r$ZUD9FtXIR"
        "3ONBs^zu8>btCzR-{MxK4%nAba-fX{ZjY27j;;Kw-S>&Nim)Py~%F6XZ<<u60uWf`lwSDg>UsdWo5d5WdN;!5bKijBFvP?5u"
        "=b4psVRmrKIvaXNtb7$E@?kVPytuux-+ggo&#nk;UoniqiiO#h^E5#&93eX)8H>#SzHiOG|IzH*@3!{Ck8ka;KiJR=I_HkgI"
        "Z8)4)1_9tdv8;cvOA4~w3NF*{!yIB(*`};U&hqouYDxS!<?!s$9-nXM~!~q=z~6N_a`Zu-uBaaPqeVJiLxVvNR4qP)9b@=#e"
        "gO5amRfxyyoXrdj>Z62~afk&L<ejO~)4l%8<<abej;POrJOL^4jJn{_}KRy~*&5LspE3<4fa>7=tnOe+{j;2d{3H_VpKqZs@"
        "Kn6<FsBv->`^yIpGE{ZQE3x1DYGbTW0`1(c80l1YV*pQ8>?2w1SN41zO1C&wT6h`?(&)~-WDN$|2FOY67RbdB9Cuk80PZtTt"
        "L#MTvYW}%E4XHI2NV_sAO$Sp0G=%JgHr8ghQgTX^f#V?`jtL<<fnMwz3U0d1?wuT$B$*jniYSsUjKYnuzdi=2XMqDDuteoty"
        "z(WUXM%#MW$fHfqJFoPhEXsrMt`7Kn_X$hDKgso`$eb@wiL)*LwEdq&?Xw+idcJ(~m=N^CvyR-y<C>+s+*!fK0wM;FXdJBKz"
        "6gOCNUXXalR@a1Ds%x&qjX6jT^Nltu}+*bM^rHlH1Yr~BuyTFdykV!rm1jZtpO!B0Zk1Uny<xx)_ON@;IUn#LDLna&fxI9J;"
        "00ZH9q>ga}34MigxhWQ1W9V(1X_7``w+r`u$7$_kVkB3%>cibEn9E7Vxq_fe6Oxo$b2XI{fD%SCGPaAdsQDNN^++Msg5vS_8"
        "EJvOU3A;FVHR<m`bI<w)i*9U+`wf;9!vdW23f*#Gd4f2-GX9ID1Dc=8{*AMpW)wowP@YT>7fAc|(oMu=5shr>Y>iq&dqMUh%"
        "JG*(rmy}Di7ckc$v%GAm#v!YpA+YffPudUzLmK`eF9%}Kvk}S8T>#PQG;@ng#yI!sB-@VC<9GJ=>KTR`O2Z0|HZx|)TftR?w"
        "TG$uQO##~WVAjz1F!*c4TMY?@Qy@+#DAfV>EY1P1eRaLC>*Y%!Tte<>Bp}{|qu2Kefcdxjr!2Ai?N0u*A5v>UE(bq8o+DI`d"
        "h%?45p&H@0_oFi;}ZeqoXl}j0yyqklYsiXfhj&WBI%K(Bo&6EV~Geq98`bLBia-?%BPK04(LpLS9lEx)aRO47~GFssuDyyOH"
        "3zDGUnr1lqtfGOp@ATwPjKryyTi)Hr!$Pf(#e<yX!0&MtgpHYhQiw%$AkeVQ(t;Wtws41mwey!9Neqi|FAzv}WtPx5e{~jme"
        "EZxM@eVRDb*Z57u;pjkH@Y7IJ=Mf$*}(uAG1ycRfddjwLy|AJs`zX`{ih(MAPPl%K-P{^9q}&DtwD;q@X{XA<`~j%L3%Ysv7"
        "u!eE)YC^NObZ+Erb?{}83HwwI>Lw6@bSptXE>%aS^v0@x-y)JFDzP9DkBW3o2!ftK3S`*i4<2W236;m?E#JM0lz1#M-+wJ54"
        "IgX}nb-r;(MVSlTixGEosP+AS_vIV=!{4rLzw_6SjI;T)ZEOAL+HgZ&+P6RMj!{1E*AAne!~1t++LQ<;oH7CeZCs&k{z6mpH"
        ")l`bgREn^akXAsM_OoPp&SIlfFG;3Z?)kqs-=>H`rUiGzq_;FzxmSs@gLr3t+0_dquJXnB<{EN?fpADw6%iitXP?@KATwYoq"
        "v)ikdEGHWm!4OOjAnGgmPnjWwvj6%L))6?<D4V>~<>g5qRW|U`PT=O(Y?*AW%`wbkygJkl{m6lYume(B4>?=lcF5x?e?RMGA"
        "r3opF&O8`D@}o%NK!^4z|7^M!r=_1YE-zyElYvkkG_{k_>Y-_-Wqci-85zq9}KKmMaV+mx2GzISGaxA(T|8cQ}CdvR0Rt^uL"
        "m+g-P}Ivs34_pdZ-DLaPG%qHG6UQc~zLlbOomY3pnRjZY~zc>5i_iwE`Yz_7pK^gZ-mJTX6uB*z5Wbjs=G_fzQ!zSYLZA$&)"
        "cL7m<yEm(c(wgmH_uKdO{r5YS4p(Jii!!yb>(tG?SX7o(rBzGTk6Bmu_T7(r+ct@HHNnat|3&~-HwbjdiCSJQtOMygpwC7iw"
        "z1V_EsZuw_cUfDdXG7so@Q;HTGQleNTP}1&9kNDX<-!_Z+o+y(08+HY^|+R>$k0{99(~VEXg-r@T?2g13udQMQ&x0OI{?)3C"
        "6r%iOK^$gk$Tv%(_04UnD4n0&=~)wyqzgw<dIx@0NMe3xe5z?&-AwanxE#EzOFL1oN}~DGYQrHtONmXySt-$R4t<>!XI9OLv"
        "}dFXt;Jq6%sJTevCMuTvNNG?TQ9w<aop5gNvNq1&1Lsgn=OOM0jWYZ?+4c<T#Mi`X;Q>$Tpq=?Cq{qIfXsEi1HE+ueJICZZN"
        "!XgbuMH;!kc=RW8JPRtH8%*fxmzG~!NV$=7!G&tql$IeP|<p$;w>-EUW=suz^nPcy)LmDTXE2Mq!l|_<U)4=capi=4&<KahJ"
        "tk<?!`wj4HliTge>}qXh8#A;DRc+%YQ|2?;*m$5McEDIEt6b)zjSy)mqx6GiLvL9=*pEYP867=2`~kQgy^YiklhleV4<e0ha"
        "9;Qc)oYj?9=X!yy??I_YO^FTE5u=|_qC--XMgzOh4lx17aTvC8rdI+7-F!JuNahFY5_?{XRvzA?2s(1-oZO@W;BNYSB`8J=f"
        "nxB>#e*C$GR*tyP?aAPIGk_aX!{U3fbq%hUA?~pb^bZ+~=`E9Jkc@BN#)}5-?7R>Fv%^I3DG~uGTB7vTL31XV+_$3vOSBY*S"
        "fqW``zIc8-`He7$$O+=c{~?3VY=IZ+l$%Xt*Gl)Q#_mhnU2rkm#j*^}R<ouOotC~d#rYwfM7QfoliXWJ==rd)TsfN<X1svPb"
        "4a$(iFvSEK?%c8V)H`tr!Ucx?b{R%dy!up}I9p&?}updD@q>becFD3+@jEr`7cc(Rb=`3^u)1`*6Cx2J=sbW!Z6z&Kcw6VmY"
        "&aDrmYyt^wx~d$(CGu;|dVm+2YNjTf%udn@3!KL?vz%n6Zfv*TYJFMS**|>!(l+XPbV4~O&?X~M@xbNodw;~o^7E`RD_&Ige"
        "EHfPlupiQT??O+bL!kJx-WmY!&jK?``YTX7srZ{FKfCDP!6Td#|$S=M>P^QT{|dHXzPPzNpCmnwWURF^=@m2W-m&@>#H04yT"
        "7@%=Nsp%!A7X}9_+xu;vSc*M&k%sJrWqYP8+_iT7X7X5_KJ{wYp2JBf(l!wn!=)%gp-B9MS4q+k+U5xeaNqYC=}w!0{bunYl"
        "EOggf#42+!uZZLTZ3zBVIfCJ`pcQZTRUM}X9+^Ab4&k_P;^;z)0xl;&GoZ>@t~!gtJ;3f@@fUBkKI`#So?x>y#^oD)OYosDG"
        "}tgc-o+~tF~Cys?1`B=^Z8z=kslD&0EY`w~@>peLPuHI-w{;&VMvzFI{q&U9sWr=*YKfSp`idj}lEK2wEcJC$cDlhD6y$-S^"
        "K~Esam9QS!ues;D1JtHb9C8I;(0M?a9hTO<e`L}^--x6Bgj`dZqVc1#o^pHJ=w9OPkz{R(?8;j;41y5nG*Hne-8I(HWjqXaw"
        "V>rERM<jLHtqPG{yPR+@p-J#3cw}EcZsp7dkNZt?+6Z9@Wn}xJwg$n7?dMw0*$z)rPb%jvsXEKi99QjmjJV$BmCZeS6kojL;"
        "<7gUXnUA^*mpf_WJd$y?OaeH#y%42Snzhjh_riB>_Y*J7vm#1Y8$_gT@kg42bPSjwYFvc9_v#U2SZn3$k!U`fa@zp_MjmiOJ"
        "TT<Rrvnh+|*^e~QPO>y0)0-mW)S_V@qh+Fo9JHpX$%kgeE`K&KnT!4L`+x)%wE>V{VFPCs;DN%SX0XDqiCqAI8aQF?IfMByz"
        "Q5_l;#+V8)96V3tZz@Sf~efKRKw0rS6x_oI#QE5|Us)2%{JQt)7LIojK$BXk~BP4pRT%;CsY-sj24y`R0D|_*LW1FRCmzreL"
        "n<2xb474-bH?1A$BqP}3a;G@WQt}H<n&rH>8oZ-?j_PRmGyxe1T1O_*SVAcocrskK->gk>WaR`?$d*zS$pSZOYi(OA_)>tT&"
        "R$@LJG;HE?Dg$)dvS$)L)iRS3ccAk|I)e^6gyp-*v)!no2!+|L~WYd|MmZTZ%H8g6IHS9xQ6hExQ{l=#hD|~CLJULaAtHhav"
        "4$Vmz;qQq0kPE8(nUep=_S(`P_9N7Xz6gC>MO~;3ztk^?-&)*YK+kmge5b)6tpOch>BoIGEku+}M}Tp4;zUuI%~RWg0-G@fk"
        "_&!3?FxtlfuTjS$V{9#-gfEkRxiNjM<Xim)oBQtll%<n`FuVRx^41(dtXa;<YVaRN&S?KI}-d#L0aS8yn&N|2eda$r>k3P6#"
        "J;+LjnVb!9rn=h}eBw#EFKKz*9e?!vLD>y|mB3YDH&{arq$ez>G*6bUrNp31HCrWG;L~KZGziq^^qPy|yufLW^EZypq{@`NO"
        "b!+tj?knhI;ma=f^;D##by+L@MD~H*0m_FX3?;W~QyDQHKg|JjOa~+sN+rYI(SB`2LvR1|pZ{6sX_3QUONDZA4YZAAiM_qMc"
        "WMR_8VP<nv$8C#EDDK!$1)QF*py`OaZot$A$-oYGWU~kHqt>N_y>R5)<|W9a%RVdJgNah)DU>aw3UjZ=T(}RNXjp(tTC4~|C"
        "|Om0hI^eK@y<tLTC?3Cq5{Yb&yqw2NI_B;H#D?`<f>u3O3l6f^I3*n8R+b5}QyoP0{f^2^4-&6k6~2)ue~wR9VuqFOe7wwnT"
        "@Jds~{v1VnVS6WEW|1YkkF@S+>@G9WwhSuc!$jBmvw5;htuM=72ll}_b!)LyI#g36jyms}4tie)E-16ls#-NOPsx>oU0d+-X"
        "RrT~GO>1N?`+}ATL1S24WnV$c<zx^9~_H1SAwP#pV1-a2{@g&-Siup~hE+!2i_5)z&KlE)FIpk?}-wb-)NPG1-*wtnwa%x@_"
        ")(oR%yF|`Qk$JJSXSbx+<WwON1-W521J1O;Hr3MVMPUn=vYpv>=ll#jMOT<*hu+4{p>TAF;B|=PjM`+*n3O>dWKX#djtyKM#"
        "9zIi%F?2=JY#cU6T+d<@dbQOchq1%-c!y2#Tb0EW7=QWiD0~KdfV@}HYRjj`hujqT4klO#K=Wcpqb$U-EmO{KqF~$MWet%5j"
        "7WPy`*#1H@4l5On}dFy&v8i4IlzfwM|U;K*z|R-?MOqsDwF&;kD{MBdZOWt=nXd)@(-$><Fz8N=zV{J>ziDTo}1Vg#t4h_I6"
        "c`_WRrC_WQ3~wtzCe;CT=Xkd=Yrm&bWgc(CsgEp6=3r*;L;k}Hw1DK^#~e4Tnyf)n$6QCDly$ri6`2HY>w4l^C$M>$zNI)tY"
        "7fQTKBzc`82$MArtrF0up3Y6Nh2O$f-U!GY@ppoOOoF~^4m@Zvg>h<dz``xQj-K3yN`fhap?f1@|3WysePrfgS*C8Mzv0R_="
        "IW#qd?nntZz=>n6kD%Ic^9I-d%Sd88Igt+{G7C*Yj~PK3-ye@&6s4pvd}A2p)ES$!rRKP*Y?UpYx^ZZ&+1-0N6H@)qS~_GBt"
        "nIqgOAnx$1h1SA5>hbnw6HRBS_UD;A(VYyyjVMTb1-9XqAZDjlwMPwD?rgKQZb<u%ge+ng1^4>b-<>?2Bh*%m<|%qFobZmjY"
        "#%`M61>JI-*SIh`sts$ElQe?4+}Jz&{J^GKu9fK4}RRqbikHOF2<KzqMT(g+jR|&izu*hZy&ms^sI%M`5g7*tXTukNitnc*!"
        "ZyE$R?-v7}g!>GIkW)sRGTeT2TkyJTI=e(BF>t~PL}X>c2Cy{Lq6Q*x{id)>?2>jYN5L5Ha`?3JOKWbHu$&e9ttfG6qKST1^"
        ">N4wpughWf@vul-%u$G}m@$<vC-^iCP7p2{-DX)Vb!^s?NRY1!iz-v|EV$H>d!6glY1tmYP3dA5RKE@zS9m3)7v1Az^2O4|W"
        "mjmBYRXXHh)FkC78OI@4@1Np+EeIcTI9>163uLf-Vg_EDWWt++*b~&b+=Br6?@6L7Bxpd#;Is>jb4GZMRt`7j4?m0={UIkvi"
        "K1L6`s-@A3yA_7ve{#h7HP+!R*ET0r7I|KV5mpGdA+v9$_&H~zQDd=HrrZ>4?q9yUr*dUDgXDNSBM#w3e5iYcSM#Oy)SeSG>"
        "Aeq#<mA1-jX&qLvDv*v^_}J;KAIOp)=&O?I_czTSUchAO1kxEACu?Vq?&W!(kHw!T96bd+(;A%qRqdfCq<OTASon3wC7_3B="
        "|kw=5~-kO;`i#mYCkgfgLLqAZA_aNQsU)mf@?%H4Z!6Q>;8G{o+BWPPYmJfKyaSjU2q?i;G$I7|>T55zpIb;==*p4z+0%alh"
        "{#&pN2VhHHRpYeA8W!OXgK(T9PP#K4t5>d{yq^qq`ryOOT=DxPS`Q00PeZ3NY2fp9C_nx#6IMi(`C3KPM!+0fe0YPmKl;sZg"
        "VpV9|SkLBm=<IIG+{M9CvPZ@WMeYQFiQb14)&mQnpv~6deI$(G0Hr}1#ij49V|Jo8Sh5#|YSPl{RcbP8wjgvQNd#h<T`yPm{"
        "B~ojMIqFJ`;N83-znRP)DCJyVnJpwwzdmvDxxMaL5T2t48RmffpUdMTvyG|NfGfuOuVk<LoiUiPYr2i?r+H?KqufN&=D=Ukb"
        "nfMOdF9gUv(kh)#$b~XJn9<PFsQ=Vg)JoCwAE1+x^>b?8hv%FJHZ~uU<d1<?Su8wot5mxpbNXJgBabf1%rvlS5!$kdRtp;9M"
        "X}aQ5tKVZ-oDLD=>^-_Ox%aXaBT7)X^r7j$4iLWl1}J(E%)!mxB|f}(c0G4u(Jm-_|+XeZ|Je!JEaWk<Q3L#if)z=yFVO$2~"
        "tnGK>l9IQP!(ob+!Ew0tzL<a@jJPKAM1^a#DW1JQ%$#TelXbpOq35-n}^C9}1sMdetI)WDFWmJN9&Jim$0|f<1w#;@Cn00cV"
        "x?x35^UZ|Kl*-0ze;#AstIE_9sv)r|9V~74((_!7gWar4JM57~@hLcLFABZYY1~VE{eSuo|6W4P)k2gp7ip&91wcm#uPdN%%"
        "iQlO`|<tO-rqM$NQd@duQr8URU7-_^>h2`3rDH@`i0g$O)|WX-jfOu=raD3?U<@jYW9EszwfMP{|!LHG$5Pu!D3K$X2?hhWa"
        "&LX<c~^j9WCU&2-1#?UP0l2ebsd&Q>zwB=fU@`R>8U9e2Kgze~j;ON=d9VlI*C8l?+x73jKT<NHSP1;yX7qgaS%n1<1}|yX{"
        "^PEn_o4wuH{WYfx7~V7H?8h361*=JTx<BC}S4=_!YN`?j-kiyF4W@4Nb7JyD`Y5@pttVFiM*_8Jf}qHA~<eQW=9TZjjO^WAO"
        "l#NAmeOIwze58YL!=4g<H?<S=?c8&Y+?n#v};l{+yGIdME1_Fh@T5Vh$k+ws*k8hMMHquB^WZzI4aBfy~P+7k4`EKIa^;WhZ"
        "XAZY_O=}yv45<6cVIi;K-C#f{3FNbGug#tlr1x!but3K+t-`+j{yUu~MmUN5%KHXrl?|q3V^-#JE-@NAFWI=_@j4O_$cBuQ5"
        "?b(6WO;w3HbGd9^V3xKb@m_UwLWaU{kf;3(wi{8c=6nxZQvWeWWUqR^}~0_7LeIzmQ{ty%iFfKZ}0x-_Z72LgJ7r6P|U3=5_"
        "|o^lM}AP{;;t7-NFO1ytJaMY`Z^5(3JPC8}G8?zErk_6X`o;w$D~8yINJYu5vk9MhkKO?Y5qgQXbnio$cGf_L5Lw74`Pjn`b"
        "K7X)`QRyIODT`LoPc>mXVSPpVGjZ^-tLbLa`~0?EDWiV*CR5hs@94&hJv8jyvR1Oya42qWm8Wu0^XM=3Uf4~14~A+cw&QIC&"
        "Zm#gx+uF9M+m$;7~>yTpm2eDR0+<TU-u1xOJBD1P0>~{THvohHLxL4Jz5s2z}R@!=%2$A0%dOIk)M{a|A2VP5Jx2x*tym12R"
        "+T?tO1Qlrrm3R`+MhN|m{B&JnJp;%|%)}RD<}V9DveV8}L701;SlTe8v$5T-wY$68_B(IJpc+tjnK)RIn-JO8$G>TEN}AYz`"
        "_KRC<YG#^67UXLypqz=+M%$#O_WSz1Xm=ptS@P$EbIWkPr)Rg)q4d?$)AsVyH1OfbjoG7cbeFqoitb+Y#tLwI*;$R`{VhHra"
        "(S)Vb1nvGy>{oZ)Mh7nS%l!?C$-Ye)q-87xwk*FRbsDDrY*5;X~&^N}aslSy|r;K~9IIO7fC51@folJTT{mvOo7Laan7Nthc"
        "d3P(G7VUD>sEQx*0M$^g&d-ednH=xZ|DtWr(4SV6$g%<d6bMhkS`*?r@ZP#p>efyQwekO^=Jl%Du_^iO!A-JJ_Z=cQFeY1L{"
        "G5V8w$sx))F0YLN<zG9ZykK0;t5flSTyxc!7p9~*#w0gU<&7!ia&Dxf5^>}?0OC|{|SGL0+A6nbPW&QTMx9*Iqg-|h~z3pym"
        "Z|`?@zdKmDT&e_!6H?a%v&(c~5Y>rNL5sW#3#hMv)sWH7?+D*&gX0Qq*)4E6Xijel4y5<+Id-o(+D0kBONMlAfPghSM*+%$4"
        "u(QO&0)XOfZ*M@5b{PqC^>+9f*yofYA(#?@ZIr(fq01Tm1tpkmY#VBk<n~`M$%}1{NYDA2NbeF!V*fMBAxI&??xfG$ypd|a_"
        "}rPc$kGU+V}6NVL5SH+%gy8v0+DM3}<Jn=>dGUpiymfj@l$G5p*Gr3ZKn&XbH%;K|-s(cs?R5d4_t_%L?xiOEgg_dzv-)xp="
        "D2@YipToq;$egfjJJwX`)HAviP3g@Q381ZcW=`$tOr1WS!FLahyC58wo7&YvT*H5I|8Q^3up3z-v6&lk@EDVsG`71pkE1x?&"
        "5$j9uOt>vJh&g)jfK=*PR;O|$@Z|vD-X)mu!y9S9SXhIf&a%pMyzAUWn3XKDMpL9Z)C=s-jDaX$K?eE^`kX6+Tp8*kDV}Quf"
        "=(gM)tliyPGY(efUb3X*j&#F4{0?}T8u;y<M6N~XK_2%8{3HE$ocT%ffwD}<@Cc4NS>A(^z()zemN;N^01k<j3EhJ5tX#mk9"
        "aGyUyym>HHC@qUr`*Txuw9=4XGvg9=OZZ4`f6iW%UtgZr+L?PA`8EGp4j^>L&_Og4go*0q+Ez+6}v#zCD+wEz(J{a4w*CwEZ"
        "3B|l-{xJFX7(iyl9kD-wF{Bi8y5H>OfQT56R|e>l*?`0IZD_d1Ccp=M5L2w@8BY_!}>agJ6x6SH+|C?v8wMqcu(`sUdq0+#7"
        "t7C>E4kGrG3Dkx7zAAR;P5rM5qiKy$31_|8|1NuB#B@79e~hB#5g+nVrsw4}Rn3=zrTS`$?B{t@+^`X)!=V6%9~?`(g1le~@"
        "gV5T^fO5~Q;3(NY#zIeW|FP<m%=C<+%wIF5U-I9(r;~Ve)xD$uW#)GvD$;Mz=KUf7{G)e6p)gB>Sy?CfJ0B~=m#lp%ou{X=o"
        "UIgF8Hr8x+mQs~qk8DVQZ?(2F5)Iu)t<?ibYG?IG;;GuevAU(i?;-%ZwAfgXT5Cyn&~dDb!frODt(PlxM~m|7l|+|8()#s(t"
        "1u7{x*vYnY7eCukfud$1kS5uc8sPg8o4sNU6*#XTv$$K6u8|0;!S0C*JO70uCU~Ou;hRLr*B6fX$|N|>DU8R8WjY9o2vr>#7"
        "G3VK-^O&Lg=c%2~mTlMH?Z)Y9aJWksx|xIKj-N1Mar>*7S`yWpdQ&@bXrAcvUz_{##uWx_N0wHx1lfRHc3K#Y@|);8!_ZpI3"
        "#wLq#8W6z&@tDvmIWYQO>DT-0So#7!+%f2Rb)aNN{8f|U7rP(+}KBiw_EH3V2b0z{o!fp_MLDWM|+fyOfMTLPI@K!D0coyfc"
        "_0H9Bl#rZ6dHkB<iAWec#3Xaa5kscN0NyzssVjMXe9`XfrwFox#9h8l?N}LR>^L5m)a9tG^Cg;gLTO6n2Jt?uPP=TQSBMAI`"
        "%A>0Q{4~2%qYq+yQS<9k+%JxYI-iSnvN$^Xd^VaNP2{hf^Yy1CtvDyr$&{|y>t$u%+|`fjfqYxr-+%pk`~8=><OL|vr~|K|g"
        "uWN=2C^ovphWrZ?#|xBE3{PW{LnaO5rl-dgf|5e^YS(|#sro$&eXk7uc%=M67&7LclQ2nuMMfJ7PeSzY<aan!NE%hfxDG<ra"
        "+AQ0z2HB?e4s5iR9+x^R*y;bf*q*yuySGmJsVy(gs;-W$xpEG?OuuCYwVq*$9M}@yL+8RdNjF`6OT3;^s=ot#rANsMzk*u}9"
        "EAKM(BQ001BWNkl<ZS7t0%mSt|M#nQ{<!D)gT?%`}Toj0rSzS7vCgzKfaGB1^V4&5j;ep6l9Qi%=Dd9-1H#+%RMiwfVTvFd@"
        ">q^>VVgjK48!<7^0z?t!RyzoTjhk}q8$4<8)Wn``^9H^uytz@QT<>eT<92d|)YbXYdgYF^V;vOZaSS(lrbZaA51E-|49ETqO"
        "ZE*w%M1v#=9hahq)V(;dh;384=Dc$qG{R1|KfzIMb$(;bh!z<MVe}c!!J}jtsU@-LVbb&FW9-=M@P!-@J`(;`m`^F1Fy1&sx"
        "N*$hab6}qOv#~>^o4vz9~6Rcf=(fH0hv3Rngl2mu-Hz5#SuLNUyzTuAdwx>&`VLLU$adbjn4dCpg~Md>ghTkOZVrc{Hbz2T6"
        "@c^wRU$Wg8f&o-`L9+8zq{^q`+xbb02{cb7JX&gy%$A9V9+WZLMw$ssp|4kTroag!j(q94-aqZ0pwUw|kBJBA$S=$eN~{_hv"
        ";vmg@8F-tBGo{=MiC6=;&=xZo?&Py`PV+Q6W)C8(5C5~^pmC;5&1_T$=hU&XoxZDS8URf?SBo{Y6^vfi$$RPq{|)!G(isX)`"
        "Ys(xmrqZfFbR2$&PF$qK+pWu8szJg{XVwu?S?z0Ri|AM?ND<79e62d)#q|R6-cAvuIG|2(sJM(Rc(2gHCHwI3FO&kZ)>~R)h"
        "cxDhejpjr&*XsiM204Ojk7Irxg8->tN1A71W3jO@AFY;NlHbTee}MJ~J8=dY1rk05c(h~e$HLlVVePxliXDg=e=ls<`N>k(7"
        "<`y9vyNk@jaDQ;NQ=&sItC!xu(=q{?eHC31%{}_8}9W?gxVO;IP-&`&5<^_3yHG{L(l=ZVsB_Qr7565ljo!{!pIRlCHKxM&v"
        "TtO6NLN&kvqIM2t$aKoE75(Nun>(rX)q|C>$HFPW)a}%RbC7W6Tww9z{pv#D<^zD33`;N+6wwMUP3(W+K0#@m67-sUai~hm&"
        "P#yTe|m5fqVi2N9f-cVF*Bs-{B>vN??&B18)<&1?k^Cm@rcAR4kvg9e?a;XLg?c_BZIy-2Ejx9e3U)C)pubH8)>)er!%fp9M"
        "@mkV2zORE;o)H#{mJFiD?#Z9#DtgiQ#E$Mn|tRu*#IU~#Li|cFe%p@UL_&ud_GcwS5u(D_^?J7IG_vHc^{ASIj=(hlPaJs&-"
        "tD>~7?M1X*ZWii-)}BvW`oj4Z`>mG}(W8=_0?7$`Yv}0xF^*al^=z<`z=G=o>XxQ<SEG~TU6DC&Bx!^&8iZ0Q1FOf%I&sp-6"
        ">>{LXYN4fX3*o~{@v~=>rqm54n`K75v}jMH>(t9CPZEY{oa-<?$1uBpZH#b*KegvkB@-X0D(96?#ded!XT*uqF#b(>so`-c$"
        "q{Qwf8ZIZlKksk!rcEs@zfu337<76(X0@NYP0Of=*5d`ri0s_KvP_Fd+D0MX6C)v8jus{oRi3C$W)8Iox+g4jo<PobNPIASc"
        "c+{;Fs0rZ;c!eL9A{1&ulU0VP6dz0q-*II`eLLh0IH;Xl1NLZSyB*9AVSF1J0UZ5029Mr+HR&Sk`MjI#8F;G$yQtQGu6a7vd"
        "v)1zdlkb^)45r5US@cfPZL7ci^)Aw<~Vfc)vT+p3@i_%VY+oy+)0CW5Rd1BWK{e1gbFaDq@`;+bR<BxNSgMl*96mz^bf%h!Z"
        "c$Qj|dC5L<mV74*^No0pP*I;fP4c)}R7yP9ABVcOmoy&@_|wr|6s^6abVwi;<UqMTew`f|!Y4?kXCRSBeuh29D@zdbv(~xYG"
        "`%(Z+VTamDs)nV+`C?)WL3B)=sMpZZDsbJy?iJvTivP(<ae!?2Q>+(X;fW<BdG!R+(!e=d$pC?e;~(?mWGMoag8pxITHTHT@"
        "HfPS)aCn5<qiJW1C`SR~0&Yl=XegA@|Sru(z^W%8`(~)Kn}8Dp60!3tN_eEi~jojfmP~F^q7|L9v8S>Z0@wUo<2t@YA7w)Vj"
        "XD_i=ra|Lva+<B<RwI-{nXBV|mFm@1_ylOrF$BaTG#kU32s-JLk@^pq*`1VK|P_K7Pc=v*huJFg-sKSs;3uKbh*3iP8EkN;O"
        "`f>(9bKl|&EIr;h#z<c!k-fiM#;CK$B1{$UeI2~<I=hoQSX0=jgwBOw;K&<l2`u5<%=T*;Y6tr!YOMCt5g?;tqM)M9?<1A5?"
        "l^RoEKw=<-Ff;ov|K&U95VZ$w*tgef`|9-zdw$Kh9k^kh4T1^@hUTM!QoN`F0iIXcNlNH0y329CKOC&fDsgwnst^^uU9atSR"
        "nWL64i_EE(wt-CAmB=zn5xeq)4SVQl@%^Ez<wJxTrc7IS0@nT_vAVIy??&$i88Yd)3-@R2#D&=-q9V!O`jL)a8tWA5ITqiL#"
        "A6$YoE^ux2*>5S1{w7x;lyBZqeOKfTV^44<`8{LeaTv2OJEVLAe4a@hh8yj*ZeM*N>oCfo~Rwts?BZsG$cfUe=S~Bma<Of=k"
        "iBHzi2pT#+G*n9h1app@(y)UZhG#mX!TorTBg7D38GpP{ZMFRu`Q<3p64hVt2VzjMVP0(zyyamJEs0KpM$8Iz=8<|nRZ9ONA"
        "(LljFK5o$-U;_ohL0?}6?2>h-YHEn?f>-t9of?Rwj`O>{5^mYIdBk}X+>A$5|#@~Z@s{&b1S|lJHWOsg!|NC<q9dz<O(|Ly>"
        "YC9o3ZV&yQV4;Ht`>PJff@nMGkK~lRDMmnYk=oq>(mf4aUW)fY;oR^3xGE}%9y9vz`SrCuzeQin?+3(~R|u8w92o^M2L0uH;"
        "!n66eDV(KA0H6?z$EG(5?g>ALvzTTaDR6{+K+edB@4x|bwNiFrG;WqNt25u&oSV>&@fZX5dtmop{2hOKEHPg2T3=-=kGcXp^"
        "~8nz960*$3FTVGuq#M{ld%XF{cS+eWCPYZ}onsX%=vHJ!y7&!GQn}L2zVss0>))0<SduWzZcK9zb;m`8WJZqz6rTY!VfRqaV"
        "fE;}i`-Nbc=&W35p6Na{ZXMb%*XVrRAfkKB?FQlALOrUBH{VMV)yq%Tcv&^TOLwz=99)B8=x?3Y2GZuXCSz*EPLO^<)Jb0a%"
        "#bM(;Av4KR){o*26E~6l3i$mOWgu-8;{DiZR(sF8RTJYQ2mW|5@q-|r@n}xl3{X#(vd?o>q(q&V-n4HnL9qmUH3rZi|;zPZi"
        ">_9fs_Fj5^akcbv65WwyW?#H|Zf{;C3c?7yD6_GI$c{LEjl3a92%q`wci-4@xzr6vcDG&?B7>I*Y9?lP1cV{Dk^*{|Y{7f8i"
        "HkD`_eOk10>;sHZLNTV<62cqqwHPRbU2;5<Kl*1mWjARpjb#7P!>>`5n+ZdwYPU-G$?4<(RD`&kN_v`ENfZ?FXDEh$wfDk#+"
        "*1$%e7}D#-dV$<R)-(VpPL{#A#Cg79mMNF5F1CO46cgN81kv=UC!sddla_PAsfk;;`t{bcQ?MN2A0zF+NXBK`KZXt><OsZS%"
        "s2ne2fcP+8gYstP61UeY#nfy3cit$aKhYeQ2Ew5AfP7EJMQgp5;<O1(g9)=1#L;7=5^fVhT{W?X#Mfs#A<Kf0er&7~9v2H6h"
        "IeIT1hJvhqAE-dN%C@hv_qdgRm>0Yowx@J%)2*e1y9F%g%Ur2ry8k5+x_zZ1~@UMI{5xhRGTKwFp@BTF=lgBYTN4V`{8`RSl"
        "rN}?ueoi#_aXYT7!1;?oH@*^t=^uXoWf;*Gq;;6RDh^Zlp))z9++RwR`ifFy<VOYMYasa@Gp$8r2Bm37a0mArabwmd_XpaUD"
        "U)to%d)8(J8TaM<nWL98j``?esA}O+I9^i!YaurWK7ptEG$DD87*i=e6@|FrKEdCBL_Dh01E-SvRHW2nL2-)q<1ms01tD&bC"
        "Yl%Yu`Y8Ro%O}8WaeUNW9>LMp_Mz5kZtcN^)CXJrk-+2lJjO86+}6*OVq8W?WO%^H7&#gy!TkI8~Zef<%?h#Y3YHP>`&k65("
        "fWDg?oH<U2~lWGcZT@Sdx=DYaahVHfDtv5p_#^bwPE#3i16VGjji$6!pG*V8N{)qpR8#Hlgl7n>gQ)Dgw<*yHw-Sx~b*VA%r"
        "1B*+zL#EQ=fM7xGeUK&i4gGgs3F6=)bRzw+BA_mvC&PH3VDl1oOd-Lj<{moa-&-sB;A#K${v3O@j!}tUV)ZFhO5V8qs)JkR*"
        "0-{Ky9JY2i(8X3+vB>0*Zm!q%@)_t2Bae_IK;}HPp+n8xzntb23YK=ze6?EGX0x`{3i7gJfc(&o4SFMWWsg_9Ylv<(0=z(a<"
        "!*-_1|M*TRvx@SN^zODOb>|@vQ=f^=A1ZQtm=q5oa==XRLPd?kY<!5v+aAjgi=e<l_?gMkC{-s7A5#YV`ZOOg`SUiVsv|Qz#"
        "*GXbGxq_N1DStI-Hq0=tNX<(PR)TGDCPt(ixHnGg1qF-i3Ec%P)|-!$bhdw7@N;+nG`)%_{+E<Gxo$Nkfn{^WaxTQBwdu?}C"
        "iymBJ)CZD<a{rAqor-G{X4)6}9e=xU{4jEMk>X+mHfs$)(O(C_FfC&BAfQsIzJUCN=H9<B+&SluQnJ?`ruX`&3B(sgF<?`k0"
        "cET9ud)w{*{UTR7RB_-#wh8|NA2RbSdhn`5*Nb_mp&+4{5Zpsm1j>50%QP4OV?=qX(Gzk1_wMf(W9Q%+z_37rQTPW3nObV&{"
        "l*dp1%uh8*E(Ni1*93D#eF8N6<0~3@kcA1ciU%AtnR%5OKS~vVn;?!r6geJlSa0^nA0gfQR2+DftRp(GNl+vT9aI&B9ZP6gq"
        "#`>&XJAa9%6qN7hby6v3H)k~VX>57;(ZZMC-7sLBA*471oVg`%BS+2nnk#;JeUEIcdj||O-ghWD2iCE_u}sYwFS9x%!Rc4aC"
        "79EQTtI%f_`IpsUlpvyS;Z|;xnl}fW}EYJ|v<^<r-=V6rmEp?<64IkyLXs8cqJ-%tQp6O^-wnxgEH#5z&qaxQ>^}DdL+_p&+"
        ">PvQ9n?#-^EFEMq<uP=&rBoutR?vDYhT(*K3J&_^r=WzkMNjdQ!q3O|-5K6UJ~J#7w;6YWPdET(BLsE5;FLn63gA(uG<zmOj"
        "b>q!Kf)^5h$$||wf&o}lO4Jf!#2;|c3dv7-0_Zl;^qXC3cSXJ3_ncJ%?N_k6rcek`%y|-OMxyMI-a1#w}ZX?3ReJwcoYFXLM"
        "8r_|vs)b;4oD4V0ZttiGL7uw$$Og0Ap1-(Jmm6pf<wqQe>q!w9^n&17V<1WJ+&a4Y$T-OgvqXU$?naX&;PyzknCuDJlR}7=%"
        "VLn-Im##+LJ-Kl4~Qa8m;f_!8jEJIMcvxET1abe<TG)Ig=b--w0Q^uA;qTFmo6xbbO)t91(%80kN10*pWr*>1aD{%`T!qsIN"
        "&)+gRpUNPl5m;T`mra8a>h#p7^*kmU!`gZ-+yo>*dt6UMQx@2SLsPqz+9loHwl|BFP4nDGvjWd(`Yz@*EYE_nBwK>?W<%8tB"
        "gYV@@9EDF7T=u#{Y40E@+rPu8BYR*<Kpv^!eWbvA-Pqex8duqDI_IyR=#3u;E3Xy|a3lum9xYIwGD?^M<e95x^S?nqtapN4{"
        "{5CX(%)GdjyY^cXYpEgY{r>I->fzhXm4M^g1Q7WCj&(r?<ufwK9^=Ka;VNV1<6VCf5+p!rWtlm$0jJkk7t7iJN#j-Oz(wm!w"
        "&r$XUS`B+=)^sTzw<m>Sf(HbQwfD`xI7+YkE|m7@w8ft^G~Qfa>0I*~w3b2Yw+K{g<VNHAm$5Tfiu*yhISBmHXoJ6uv;*#cr"
        "t;*4&pc&jGz&h1?<F~>ARbGTV3ylElHb5C)IK8fAc^}jHU&Xtz>il|?$jlMHp;FFWW2eT?(Mq4&${fpn22P~LBhzlr;zZ3&%"
        "{4D?P=8g?Oa<=E?FE@37D%I;}t19;QO0{xP2geNZFvFO0AGbPCVW2sYI4tLsS~8Xcq>FAL%NlneF!8fEDRh`Sj+G0onA1juH"
        "AprbR&J`^18rmJA;Xj=0!Qamc2D*t9kq?I8qg>V$r7$@1d}+i%x!Nd5j`6-WTOW`PJQwRn&sZYq(X;P2#`&-v=bGrM9|AfAs"
        "ge>k;6EwbsA_m{{iqIkc1yH~jop%l6h$zqziw)#-oK@fRviz~Bzm)mxKr^OB8B-xe0QG*xHpL@q&&du%JEbz|Ii{ZwD|D<s("
        "bhPcgLy$GY@$&xn|9nuOBuKpn?J0zsEjQO1pLFC{f*yf_K?ao;jqAN3tjP#1<`yytoPdk~M`#UQc$*tb^U+GWk7A>1C~tCaY"
        "`3+OpP76ig>*-*kRYIAaCKdJ@Bxt)jWT{T?ZUSf1&?HO1N}gLfi&wdv~crW<(&{vL-Ht|QXtSV@ElankDX3I@5<E(5p^vx!N"
        "RAvLil&&2R$C|cJ2-g3{I>L+C7@L8M-VTA#?7^V&Oq4^Xj-ZTmu3sFLx)F7KxR`Qp8~#A#0B{#_ZV0NpmzE>55)56ha6Csa9"
        "Q8bW)?S#pV;lCExGSPdizh{YrL@1H~wnYTOaue^Mc%oPrZqNhb(RtK2xT2N}2_xS;b^>o9B%N)EMg`r7g8aeP025e))I-xuT"
        "vjzs!^tbHsA{j0IqUGx)ddKMy6^&`cZpJd)4>brVG%zo;l!s<V>j^icL851=R>doGDAs`C_s#&t4C`dxeyZuRkL@5z(Gw^)}"
        "N5bzUo8pNeu?i*1_cep=8U5p<tGt}(2$gu8VSu(2FrkV_laFR9e3*CTdIJEZMxSjxAW)q)$Ng0N*&(s5RDe7n!p`@5uLd}X>"
        "4_{|$elGlkp?84WJrpufhH3IuGmeyX7n6kVo;OUtjWnR@4I(fQ6u;q3Bqftj-%w7NCAqSld!tqgJL21u7+lt#+J<Q76KlW4M"
        "HZNDL`rBloX=HfV`3{Qz4Qc9nJ0!1Z08o!89Px4&CC-uCh$1%}oFPkm*D|ac4|}s3`(BwWmJAuhWOlNQ*@Z`+thta<<Pg1W^"
        "~wXgAB!HY;?JDE~Pt9tS{MH1&Np>s49U&2?eVpP|d*&Sbc9e$L%J1DPRkf@=8uPY9w(ncMg8fAofqs<IM3QA>c(+5UbnQt(Z"
        "3t+wiRNCcxZW&_9`O}+KHwB=P|`+Y7XY7eZg8EuW66z^+U<zjznVJ)z_Mo9LSK%gx$+cQZTv0hC%K;k4IP-J}QiyfMybPG2i"
        "1EgJq(+4!ayW7fnHUnIU)S48bWdbWNq49kvDP(OYXDUttCEnI`!kW6%v1-6BM03ivAWXpA30;0p$VDQ7mUEY+2_lAZT#~wcg"
        "04=0-3g3@?4dNRJ&AIhcR%;xnBw>v@x{bha#<KkaemKIDs_~RsS$FhiUS=r=iXGeADKIjS3D~(`>`hU`JjqMJ3NSIXhN8v=6"
        "ZcgvjK#D=UQp*Uf^sg!_}P5FkUR^2hwGlRSPRuOLdJh=a#ZD*B6qqBq9bzzj3@|+kX6-#i#dRhNL5bF=$7}Ecz<_o-r$njW&"
        "v7IVAeh390`fl*$9HK_lKikbId$SUz=Q(j;(kqfXJaGoKo09>0v>>~Y%2rRcAtQr?N_fBShHvcGnVlpPWb`K2IbL?92UoKZB"
        "KBsnCH?t20sReGC#uZcU#PfS6?TP(%3Rj(}brnx7?5A%r&&adZrL0~*g*?>*}nhtN3&PFBVA)z3N^JX2mV7c@Z5f-MqSlhPv"
        "oi6^{X4RRloy!k}lE3wmjDU>mgnN>-?kF4Oe#C)*h`j52LSG27Pj}zF4Z${dPEg^W8t1A5r6wQ?qRE+`Cz5Az$VE{I^-oZ{5"
        "ndRD4H_1ld(4&4jLX1vfP>0h+`HXf;D$O!blQ{yn#ew-^Gub2<}kk0WfU&Q8ZO?`2oYmBBCF<UdoUOy`lLSlk(=rg#hXUcag"
        "km+!sx_4j&RK!vd=Zn+&VApcDb>aHw$rh)BwijPkAvjySZ|*J#D?>Fu?z60-=61``5djHb_XJY{-n#NfOt(p?yCsS2mP|M&5"
        "vs-S2DL1{8~R@h|W0)OM}zzpN6eG)>U7tE^n0q-=I~x7Sc?oE6z44g+{RD-yLf=Nfra20}Mo!^khBR<sa5U9P~2(UNksY)Rd"
        "7VFwbocCd1BrE;d)!WH=V%rZHK4$?bahy+VP91-L$Eyd3u`+T?GYK<Z)D5rMZjD4B|0iG1@#mfqVYbha+&1v9w?J@y44e9um"
        "a(FJ}NM_h-)D|#0tUh-vE;P#p;Tk|lB@p9VfQH2}Dcol`X~}l*o+6%x2^;Ea0!d`*BO<Ndc%y;!bcDe-L5e||44y?QLx=Ar("
        "L@i})Ln%TZga3SZLE@Dt2YF=9-1T~qhhk&*ZCuSerNCRcY3d*lNUdPi2<dRRjRIAX&1rygU=C=F}N`Zs`dnz%<M$;ntv<MYE"
        "<?Rx)=gI94?u&`zufX*#y+l9ggSH2XQT@CCAIZi#Nw6do0;}m|RAY=;)K9MIRV9p0gls(v)=^Mf5AN7@(a3HKlf+{q1}ue*W"
        "uS!|}5}{-cIZh~+`u&!Ll6bP<${we~{_BfU409Hv6Jwj3yPob`T;Nt`jJ*A^s;;zstCfg*!ulehLhX0SVS>W)N%kRXGkMx{W"
        "x5s<CUM#yLqs-6gwhaeCkS0CFKIAHi6=@~l0E|mlPobtHie3=mB^g1>lsLgaAUK-++5d3jJ5@Nb8sx)j=@}v<!BaFmxJ(Vis"
        "?W_9<GJk_tq{W`fDgh(X90Bnr2t|-xv5=HnErpOzMJTV-$xcI-cYcP(o-h|!{_dy;3c3(3wHk-;p}uHbQ`8eKU6KFvf4={D%"
        "jxIV&wnPub(vj$s(noM;#X}yLH5E+b&hHfI8Z{ozFyhQjYjs_H5^Fc(_zm9!VdCmvA$10=B~rLA+-SM*2_}cG3N{|97batI@"
        "@mdLPbD|xN+%zQHerbF+4hw;Tw>XEG4|EpoN7_l7Nt}2PBX@aR@?M(3#Q(7;fr}Y=;}pGdiEyhWvy}D?o;ipX2wF7fXEFf_q"
        "|pw<9khTIjaZQ(RP;4IL6^d_2BB1x51j%x6i`VbVhVRLR{jD!)Etpp<pdtdb~b_^W5wVWbDTXj!J9hYXj^`Z&QsGf%wZ$;Bh"
        "XCM7*CpQ)<ingmH5A&b}3J8XT%D+rdxo(0|s-L>Z%rn?(YgS@%GAKfHf!QaDis9Q43niKMvaqOjcbrJA|8e%Lp(gmfNb8r{O"
        "#J*?JMsR%Mcxj4;e->og@893+x_EU5#~ZG+I#Gi>i}P)RohNW{3;9c!uELRb^Lh4{_J33KFrM@2?=GbT;=Qj8ER6h$K5ANxi"
        "OJ37{WE=UaVf)ExD03?LNy;W%{@D<nM?Z^LisTrvZsWxl_U`~oGr;|aCs4E>i#_GzNzd#;Lk!Mi@t`J-i`=l>_Wa+_pU$3EN"
        "Q$#(At#0i#JNR!zcI6^v?IYAKokaeeNSp`lFHO>Pe4FS-4+{<>VNKQz<xohBswQ{f&S8={!t>Z$F;%dCm%uf}MY#5In_QKpf"
        "ZD5c2r}{iTI;Z?@SUwg>@7BjdWeORTO-dxyYZQ(F-rbCo9pe}PE|aFWFT;l>Zj#ZD;q1>B^m-DimgU2`LVfbDk3LA1vK$pmD"
        "i8`|(g)<=1ajb6?!MfWNUi>K=cPJ~bwpUgmsQQWJZ(ir77M`S@-G)pxE80r*-n}w4YQfoW!A|i8)H{L0CU?X(GmmEguXmSfe"
        "$`dyrs5)eivCJZl0jk#-9e<E$oyf}Qog&=dF(ZD=G*p~UsGixBd`Cn^+{r{eEy{U8OI@=Ag=Yi*QyT6~vJLtkyeyD`W7dsj3"
        "V;dneDn^NLwZCgP7f|>OGZhcL=yv<G?^p3QkR0gwD9F(P^7VCoQdG_gVTj5%X@GQIcYlg@XF}8vc_u3Wx!Dk*`?M(D5-|`)1"
        "yR!9l-<5m-4sxeuzc13d-2f5+MRkfOb`mSSp-uR?`i~8(2Iz_swLwk^Qv)b|uEowHWaK9E9kv$#e}bPRBIJIzPW&@&Y-Dh+q"
        "u9oH!n(Rvh(t$b_thdp47_1NSunNzj86Hxlm9W8Ift;(rPv`&dBsbIgN+Q$Xl;iLXq8g(JHtaGK=vLV_GRB%?_XHUwuMT$CW"
        "Ys@z&ZNo-e{KJ_Rcd{POX%!zP=gXh;K1~>}Jj{cOtyAM$+MV&B&f}X^A@aVml!q|d;{jlm41GP(fl#*qYNIl^{v)HsTvH1EJ"
        "ysGXn3F1E0E)%LbAe-%@CMZ0}kKpunyPbZtdE&f|xsN{&<bps9og6kSp<^Ksi`_mLrL>(!PXJkaM@@r1jhN6*M(sK}b37oUw"
        "K&u8Wx6;6FCw&jyA~HEBsf332b_h`a`*>+XGuVlw3_eZ(@P!o5&8`jO;{j=2Ld=Zd>9WFoZ2xU!$HeA1Xnf5mQDd#bcBSTQA"
        ")v`m;X24r?WC8IB*e9p#hLrqt;bud4J0C+>blXL3PdU5Ugs<QE-SV3(zIWxfvyLNEg*rfb``ULVy{Y*R=tPb}_m_Hi0gBXd>"
        "OaE*!1w1mSc)B2__|mQhlXu>G;7nj>5_6$cF&F=wNy7Fs(#R;>3~if~UjT*@Gwmk@l#usQRcgN#OSs65gICN3BwSU7H#E(eW"
        "6Qu3{CTi?7@{)`*jrIU`OhOo_W4dXh9DDY2y49E9#g0f$}oo}8_pE-RiNr}YSgn>%q9lodT(wMj$gE!G|!DdgG001BWNkl<Z"
        "yra+U#KW7?bJ*&IkAyK-e!qALkbnC+aG_u!_7{(is-A0O{y77%OB1QRN8;iE+Rbsk>q$ucWF$MxrzV)_m5_LI!sYv%qg_X1+"
        "?*DDK;or(efioL9C?+%?Zd#BF8yOd5d~bsz2$qw37gZc7tlK;ag(=u@*X-~--pp{-OG}>`1sxQbIRL4#pZx)wkK`MF^taUn3"
        "0Oa4g%pFY;J=c;Ac@<7s)1;!kl;+(J=xwy41))(cf~u4M7#paK(1rB!%mADaeqPnUB~~{zV3>(M_kU&_z1E9F=5ntR^~jlc@"
        "m;yrP4^!6-G$eAX%DDn^bd19bP`<6ImSLB~dkoOXz)X%nGx-`F*qG<4UTEDoRZG*H|t%}_=6ixP~_F%_9SbToa;8aXtwJQsU"
        "aCMcxAiS_EXlxG70^7d=S@rcveGXjbU2GL!5z<A1SopUA*MVOz-S<&Dyjyd%iu#6=U36_q*pfs-y?1S(Bp=piC&I=kbfPYr4"
        "L*UPIm>m_kC_-fef+zlmm#DiiUIoNZ`f8xBLcJ(edMQ(qAX(s{>6)AZu%F7nh$Yv!=0lsxr#))Zd|)&Ei5AN@zZO$49KMYF0"
        "hfk=TN`E!x+5Xnb>F-M9j;~I;DweFM?K>2LQp59J>2&a6b;k|ahf0$fU<I%N6w}K{J=E3cswhGU7&FPeFC%8DIgEoBtV+7f_"
        "%04|5vjS`a;JfacX|P9WgwWFdb=%x2&M$2ZFIli9b9azjKKoV{r~@wB!B|(L3>1eWHw02&VLbpJ)oQ{nIWjqFd*|*u#kEV@R"
        "}ruTRmh`>?bcO&YX6$9~?c9d7(wyPW$q+n?U1L70|wC?A4^A&pS8DQj@BE0s%$I1szJva~^SH=Ht^zyXU8IRwW(j$U%YxYq!"
        "kuLM6y<Z>xC#3>R4Op?LZ%?k1Qm_>)><jJwWR&x$TIB{_)0!Y?fbk+)i0^&wsrcNM&G&KkWNc{wlxuXhDHG$u0Qx$CEoo_*F"
        "N)Xcs8Wzb1r%l)cRB3A;QNT!64Kdr3j-3oQa%^IW(vLkvi{am~<53wt0i+Byf4UFj_$-~RBUi(n&m?=*OvxzL=;twk!=;iDU"
        "5Q*1pJ6E_c?HIFg*}v^pPZ^l`e$|;kj$Cx8L%EnuNub{yERe#A8lDx#|9+0#VXqdfmzmtN>N8g9>zZf1P|nu4luu-=XSc@0b"
        "RMQ1ZjB%wDahYryE$@$ewr%ANgDMW05zc;7c8VZjmf6gf#|Z2n<UyApAJA5mxRodx}>qjMR(hSQH7xSH*HB`gRc=)yi^|C?a"
        "Fzeyr<|j9fnIx`%ux+7yBN^Bcj+c|>+Oa_VwzPuDT!M)_5pq7$O;7T3MwW+Ym%(&2Vd%0F5N`7Z7k_jNHT4<$;!(nm_j@xPC"
        "s9y3K1S3j_rJWcPPkHr(0<;4d%n32PF@%R|u{a68d<aLkz{-O8#MI&UtHV(yKqs0w>%4do}8C^J_Tkgw3&>@Ew$&RAH>uV_h"
        "JHpLMLH&0lI(G4!$KD^Q-8ga)vQmE!m(YkitTHFv4RjL*L`M2o9=u_2pd3Al2$yEk1l~^!xJHe`z%ywh_Gr=N8;*oc|4yg$!"
        "LuCRY6_kE$#9WThqohV&cB;ym_AlsxXh%pE_OD{Ax(679<$i^;1yFZ^>DayN@ppbBWM~?!nx2KQJ*a|GCVvSwaPPbgV7iDws"
        "nv1d`f~418E1L>E-83#~K4GZE!xWNQ7B!vO!5a>Z~2PYC%l(cm&}{CYv0J`ln#~boT#$_TH;mk~FyzJE0@hRVBKryQg~^Gni"
        "Q{Rsu_ykw&BOm1g`8eB<N(E&c#LlMicH(qOj4E;I&%(XFaWT#+ht(9ZGi%Z$vcs=G#2S9;H#sGB!MWW*=jj~_qoIU(z1>5xo"
        "YmgNYlfWnEpMpkvIRHonbU4WqP@2|59Hny9>4S}LZ{05t#Z3@OiQyS%K9pAh;_1kVj#fBPG-r;s@0@LK87%+9|5HA(sY}$|e"
        "Dns9TYWFC8I659eb*&{9y%0l^smW*52v(~KarKNSrIT44<PjPR{#b0{kDO^1j@dZ+ZKGrw*8!`1x8BdjA=_}XwmkdYl%Idxt"
        "!o3a|Imc{JD%*uTOOF?W^Tb$_Jf!W67Sy6JCme~_`liN43K6YVBa#(UnkA@+U6-6S`6GdZ3+yWP}>b=PW<rs`>((G_nYjkcE"
        "}F)o40*oU+*-C-$YV4H$D-o4doh^>2s2~&Q{lLQ`uu6wQcIY(#E#};bQ6fLAuIF`Co35TC-`VtwSF~L@G-M`ZdDoYg$TG8iU"
        "3mlLQ0#=Pq&+;x^nM{if@_z;;2{E?_JOuoHBjM)+QYS$-DTX^!wZApZM`CT$2rPlVPGMKmXHn_}?}>rK#%8LylwDwPiQ$q0|"
        "=Ib_lCXjB^RHW&M%&S~}~^X@(62uq&A>F)RjkDGgB$b%doId_IQ>YD3f+x75HlpJ~IjA~ulM89U{I2+0_ba(wC?-4zF*7my@"
        "a!JiJYhXNVVy{c#ZkYPWIfu~{?Tue%8<*WHjX?Lk{HAJ~*ETLUgwy@*j!J`S!@p%my2rFJZFqa{uGuwr=(q1{=zn*e8+=RR?"
        "YOX1zrr0#tSIoZib35E>iKDU8q%)r6?CW!+urDGQZSiMXHZ4tRH6=p;Dwx2`~CXSN;233cEEERjD6Z~vKKNP%_0JtXizQcL8"
        "VQq(DAS~{4AqinE4>nP%ybc*N`o0N&4V&-}Zyl-O0WGUPDuG%784SLumy4t@(MkoqxMQuQ%H#cHh??*hk9lBHnKhHt%@u<8g"
        "G{2iI$88c}ahWx0P|Z?!|lh{@-dzY&MyT{nXm-Bs93$(;yA1a~1(Y>&gITFVzxjJDo{avcVf+?=-U=4rMc<5+rv?KKp2$|17"
        "clC}6S#7k9vuKG<A%{d_6gnB5twbv-^rqq`42DqTo)VS822KgcC%chn`&I#Ixqk8U>J)O^?ZMR(Se3^qF#Lle>jHs>pQm=F_"
        "guS26$TG3+{mcQ8TDt{Uiu~o2dCe~JoU|c0>e{uVlLgTxKsKK1yW|!RW$5IPSmSUxCPEMg5w*_8-}9}Uh21`Cw%L8sWf6JTk"
        "T^Ntc1O&~(mf;s=M-<9<0~g{xZrOVe#a>>h|}H9n;aY8xZ8QG&LKCBbuT?2fpdc}UF3Y%Gm;3%_IlX&Q;IsY=1`uKt+Au);?"
        "K}f->nV#UhZ+v*Sm>S{aWVH+S{G(`^*;f0itlrJihtyA?WcY@AJ(+pRx@!iin!-lacks1JyTkv;(gPw@F`Hm9!zE{Mn+kT04"
        "ZydUbktul<O1&EWa%)mN6tndEHTD&+)-*-t~`UlqUC5jaa(6J^%~upn<gw792N^ZlE--4|co=VyqYlYZEHq-cMY^-h)?PQBQ"
        "Rmu{UIU!b(>K;4E(?V7k#Hw@ApuGwqamSg5RAZ(694%@bx`RmwCRnHn-J|4Vg*Vh3bSo-y3?@D}wd3fD||M=(gZ@wD*zSt0N"
        "y?yt(zN;O~><zBp>rLDJ&24KpLC%`uJC%!fnWZSbU03qnvkk#>H(g}k<0cH}ZgZ+x_UesJ&VDY+HmsW?#%;>*n`~?Lx!c=#-"
        "3AMbvtf$iCT`TQV4b$PzV3zBUVqb@44!n?lzdaW?W6sWzWsXGb+H9`kgxG4`<iwiXXQS-k()NK{VLUATFg5q?4f543rCQzQr"
        "sSQ$F&c_{G=H=mxFodQ+i7EZ6Dt$)}TW|ujz)@`PVbx82+8_XFX)uH!x6_4OKQeF<Y-+$KTcE)OCQk$;^GWRz0^ZVd@+r>VX"
        "S%T%hK|3E3S@#VzRHC3&}KH!1V`I>p>2Os?d5SF7)@i9_%H@LnquaYIVd&&!*UqpjVvKI`r78|QBR4&98KOwQOn^ZzE>tV)h"
        "f@=dlN*=_mK8*G1^+-f)EZ-@KJ&iveX$af6F+rHcl_U&-U4tB7E9qb*k4d+T3V&Tafhi1q_q}|!6WSHB%#r7SdeV){PvL-{0"
        "r1tKOh%gcC2ule+TUvQ2U*W&UeVtZz9IKl);k}gq{`v3!{XW}yJ{>iwwBL-Nsg;iSmN);M$^MLW=1z2b=#cr;=hr>IgT3AMR"
        ";MfvcCdpT?AvVnRn9|)OQ}5y+Y;-Oh_OEoxNmnt*bbAuBju`M7w1SBM{pp-D}dsrH1pQ#rrvQX%pr5t!-O4_l6O)jdYM&0S_"
        "+cC-;@yB+I<e$^(^={AtcJhJ%i_(L$_1>VO{EnoHJiI<BzN&7L`Fr^X^f<IsTcqeTVvB@0J}LvV$G$U<dm>wP7zzzgcgH?k>"
        "g7)SfwG#_cqMJY5IJ#k@5cZrmr=0Ps%R(eZM`_17^kZoDm4vHqTN?%2za=X`_G`Mx9i>#*0UT)xYO=$ieT)!n|$m?wAd9<w~"
        "Vm0Lt?Gpwy(;G16GgMGW~;E)~cU<W(c@2SzD@s8NFBT4Y&ak(NI%g#AOi$txBL$-Z<TU_IyGeJbR<3wyjHmn>Z^7C~ZvP}iG"
        "H-}0IX&Q+9di%O5#r@~++f6Ce;kUi-^}FY_m9{Wo&`bObsr<YDX2+7<D&p<$EC8aG9}5OH)xCSp?jdFQZrQ;hJJ`VvcCg=5y"
        "N#oz4SbU>RGH~Ogx6YU1#G-5$jpoL?jP@V#%RM7n%CMIIuEboF!1@Wn~EF0-|IR{ci9k`)3@CSJ>QqC+}ggg<bUT?kHh%RvY"
        "bFw4{}RyJX%Y*o6p5xw}ZVqc5uiJcCdpT?Dy36N%cdAg$S8(xV8?@CM{=)%lnJa2B_LirgmP=Hfcon`=%?z9k$ga+{%_n^Ud"
        "77jdaS;wyDLtJ5|WRx<@0xpS|aPsddr-g}Sd_>`l(tCcQ{PK6PgK?yA<ke(Zdeq=^MOjlzvQ{*6ToZ<<;?*xPFdhwNYnJJ`W"
        "~Pi^RsT}$UVQDyZkWy5XPxAk?=sMj(7`L`iqw>`e^#O<5N{hKE4CN3onyG_Rp`#n@UwcB;Tg#O(jTR|N`%2u$28x`Tzsw?9E"
        "?01sx_GK-Gzf;?fzw>CXx7R7%NQbzoRpok{+4b|<g!{*>5VW`ZszML;?Y4tMcCdpT>|k$!?QhmXz?}SWM4{vOdP!wjmUn+Mr"
        ";>l0HT6BOzsF2?m6eqgW8QXfFmt`WNN!g(BK5eOV6Yr13N5=<MbaCTK*r`sSSn4qg_*;qmPpbivsOuW$x#TTV(X(cx#xNNvK"
        "IC_!}vNx(LGA-cdEEw7gharq-hWK_S(TAJJ`VvcCfe9q#SXF4px@1m*;IdSwlfpYlX$m8^a_0v6~*>f8Kq+v*QL^6Ol3H-;b"
        "_M6usFNWU|U8?rLqnOsbi(vcumu?QeV=oL|H7ewF=$9qjAbo6UxU9qeESJJ|2Yw!H*R`P}y;+#ZuSaV=?xKv{G9-J@?sW2rg"
        "&`}T<D=EwJ+ciZniHOQk+75evQOE0!$+c;I<z`EM?pcQ{h@YNP&dJPWRug6}yU&+A^cBdU2vV$G$U<Z3kjm}IY3ezpezIH9U"
        "*zSkV+dul2UN`?e)|(I8Eq&eJy~dWMCH46{jX>?gC5(CxFaJ)vDaGfjL4VV>>3w;ygZ-N9;E)~cU<W(cTWIDG-0jX#bo5T!Y"
        "b~^I@$0KY+-MSk_5Z0s{J?zW;TxD&ueerR;J(+k%JVm1@>AdN0v+sN13Nfm2Rqoo4)!)0IbVY|NjF&}f!I6j9zCx6swnR>L%"
        "}?%wsl^7C1@P8it@g9x!wBKrEQ(onYTAR?}HuecVP#I>|h5w*umaXQyP+T5x3ZVI$if6WcU949`nR^kCM^kEU|jhw|IJkoF("
        "1O9c?ysE!g&`q&&rM&U}^Rn{dePK`;;YPMJAmssY|9xp}?co!vF&?^_V|hw^ZE-uAx3_uM{*Ehugu+{5=GsZ|SuzVhxFY!(n"
        "Lbh|6XuoW%)ukpDoe>QH0C&%s{H})G{7!G!$4ep=6NBd?qS-bW+<8EWO4e;T7y32y=;+=ZSo95$f_J;HKU~j2upt3>r-uXKR"
        "O~b+=NJHC<Z%6R=#yMi^p7FZ4PV%`r?ntbfS<1A%bqe@7x6=+t=Vl_YF<S;T)}Wk^w)`skJo`fae7Hh$ZQsn{fdi_PWN1A*S"
        "<0Yu^=mq{!hCmv%{;X|LYilKU(cblvIuJ}^}5G{9qiX@u{a2FWUTZ2*E!lmjW!O>O?FLbWw3!oUBJ1tsr=z&)N~ju1UJ9u)~"
        "vCvZL3K{`99aYwxgzvi2yFwD^zWbG|v!csa{jFrG<q3OyG|#$9OH&^Ok?>Tl8HkNS%U<YC#gl2;*4CjtfBBBT;#^T{kTtej#"
        "zkt(oKJox$xQ_+}B@?JnrMVf&ZQYk+I<9ysXRtL!V&xaqJ6KbBK=lf%AmL)YCq?AwKX@7W?ScN$}UbJ;f==M<*g{fm*F?e!E"
        "2kWSNGQTW%Kx0~m?PdM0HY+>TY2aU279x-#F#trD1b9c~EwLZ?(kUXNp)As1wTD>vDC_<biXyXtKI+T5fw&QBfb&hLhgt%)F"
        "wrfN|Bi%1rL@Z2tW0B6KZ7TbVq&GP9xVCa_cC)WfP`4qPutyyRXp#_pWT;orHpuC;aUJG5-P8HARzx;uIs}x;=kFo+p#V+56"
        "euTFY{9m3GHoAf(8=jDF<4sC+IO-5=xZJ~_O7qO2m5tdY|(%X?yrB`k0!RZjb?UtDhuYFke{|h=}g-@IjVux;@oVTsLO$PQJ"
        "etIVQP9tUABcuzOQT1H63Q73_*~iXlpc8i71Vbq>&bwk{{|3uD(IoHPXq+k`Pgpp(zV1Cnrb2eK;43w(Zch4U!E-gPSiu)-{"
        "~nL*BO6_f6pKgT20O7s>sydjGp0L*n94e~I^3p4s(EGNnG;3(V;odQqL)*z6AV;e5LNo_nXv8#fV?CAe)q-i9fEllf~~=)vB"
        "0^Xsr1yL4jwn(o#k$x>_vnf-%fwrE-%(+&zQ6`0cLX>0Ulg<@5p3Ieor{Ne;@l1r)rZI6y?Aca#0iI$opN~ghmLWd}b(Mr&j"
        ">oS8{&K$1y#I6D)(sOO(1S&>W!}L(U(^>_*hMpN>W}!*M#^eg3JM9(xxBuA*U$`Iaq%f)5<`6Qi(as683*s-#>m3hvuwS#i5"
        "r>SM1~-pLQOhm1ha9L|g>-I)TbkQs278<X<FA>2ieG}-u-5wpjg?n(x)R~)yGG7e-?qq-Bek$-Rtq$Bg>;+?>8jcuqhzcpO+"
        "<~+SJ>4EMV1XTbHlblL|y`;KCNh6Fo+A9YBV=A{}mlhwmrTX_;s*1Fs78f-IlIoM6At0H;|iv-9e%S!b^3-2S}BB+?*vtl(l"
        "&{N1Ux-ZZxG+t{WYHZ?|VY9kROras?i5K)yNHx5BPvAe@<Rv7G~SQa1jEdk!%)Iyzkc!oEh_bx6=42^-<YUDslk0BjD_aLf}"
        "Ct2^{vh^FdMv_0C%3@sfr7sfDf6)NSNuDYxg$Z)J$@Evc*ZBI0Afv~SI=>kmq7=3G5i?R<<1s$3=*8D1oggM7CZX-louQ{uH"
        "m8f&B<YKw>CKWp(Wnf%@!zFzaO1;t6cd&!~M(mA8rEOmOId`)gX*7z!9IWnu25o$rP%g#eHbPD~o5uEcEk26=9KsfKsOrXgi"
        "#Y&;Y04}nT;8E=dL(Izpj^vAo1n)mi_L{<YLtwe!d6jYS67I_07()d4g*2$byZ`M=V-eCH6y~lMb}mc!Uzcwvp6#D!vJMq^u"
        ">jPDb4HTj)VO!Z0MYsZ8s{8U%OM@F&iLF+PQ8<o@{LTfi9Mdd&D_PuaSzj^wRwel5aChX!_9PU<VtRTK@RohyV5*SNmfa+jx"
        "!Typ%}$8q<KO$O3({MuHeEGXh<Rx&@ks0eFlg%F$#KJgW<=<J{g$h*hBekz9Xyq>h==j2*KK#L_|pipsgNSBRTS#7&`;BtI("
        "+QuI-bB8;$%LM+f=6-Q{J2pt_i$7i9VWrYE|tE?yS)4Al_j+u`2$qOOjK7V3FfY+I)2Rqnr%ihQ#lVhYQvA=2gjmn{54uQDI"
        "^h%OQJ&ddc!`{zQo3<%x%j4!LBB^^^DaN(UskTE~H3-rav)M6@PEL^`L>@=@@>idsE(<(;?+H#%XK1PpRaF34h8M*OudY^Dl"
        "nXg>XGbSEIy%zlun!zL3T545UDQ~W6{@;I(*|n!(MA0BjNq=PkxT^fCR}7|x1k~jdwuhqvF(t1Jy_BgWtdNN6Se<!Oe4`{Ik"
        "%~5rns+j$9BiUCfWa*AlI;<M5Yw!-Q(+E?}F_PAn~W1-8MQz*mnqU(^SaP2$Q5o*4D_%OQ5(yef1pW)j8U_K+GPQVZs;|T^n"
        "JNALI1&G15oxqv#q$aBBJDcyXO3;%3E88GB8(jRImiY)Kd)Xgg&jx^98CdWL>=iRPj}w`LRY3G(p_`SA(z=@czulu?2@%+Tt"
        "!<dj8-TV_His=<r}XB>ld+e_$xF{?pmETv=SE`-);0o##~GOp2wIdrh!Cwn7@%)BO%0-OyT6ZiObxws|4;+(Nf<)b#6E#|h*"
        "))^WnUD~xs)FZ7&7j>A#z~iG4K75p5mIKuas9q(gf(#!&p5f_ZV6g~MRb%8cAbFl6W+YhlNRj}LXF1+`oFLDLd?h$P2Z*}Q*"
        "Cnpzz`S3hs%!KtB-oHhx8K_n{O$YP-FQ|NMRG6?_M5Wn&hoZmjQ2=YvIFE*F}_bp?jgTEh3OI9O-g!G)#dM`9k+Z(+Y$Efvr"
        "pe|KZoYg;`@Vljh}19BL{oe%{yY`hHY&(K-^?6$~E#Z#)xUl^(C6;pP@Pb9P8(wV)^O|1Z{~VChnD>syj4wh%!4u^6-76FF("
        "KsKm1pi2dNe^lJ8jzCC7}2Sl?m&)s?ahUDF^U)k6hT<lvI0wnSAvLvi^W#pf63t}0CW2~JKPWAyX`)DIqD`u_W<q7k~7DNOP"
        "mBSCSZ3TT4Sx$*=T2M!PkBY({W?n+v?jVMsXfa8vB>=4)-?Dxao$RSfH^d471KALl?%mzG$A$Z|d1P`nGjdSy!JtH5!y;U!Y"
        "sJSCkVUMS6iTAQ&9M6ul7-Uh5hsP<-#y}nbMGQQ7Fhf5Z;dtuyK1NO<Fyh~i6O7|yJenq|s60NNV4MM@ED)m4Lm*BWab<{Fx"
        "@bMtWlca1brdO;X<zr7PwH>}%7eYGZOisO-fAP0Ne|(#k}+}PbyJ)%2slJuw!a&yyPF2`=EuQCLcrK)Hb(Z*Fh%o3(_D1F=Y"
        ")|k?QIy?(2V&1y5Ig_-%7Kx#Z6-)KQ=vo%<>A}T#(>?<x7*k#f(49EG%AP{)-=@{^F;|7SEAZ7dT#DAdh<l6;qZyin2vn0PV"
        "#yeD&fpbU*tCd>k!V-mdkMs{U~lAc;c69NXye@~bb5%Ud^^8?i&Bf~G;&7O09>s8&}9UKNO!9MEG_#TBac1=i0`@SO+8Xh{Y"
        "OBNPcMDY*i7XhViloCIzjx~z(osBliPILqZKO=LrV5jx1Z>*jH|$-*4$V845NBZthX(711LJpwbk1^>~@{ATER0FEF%aP;)9"
        "+${BUn|$1;IPth4MOBOUvJ4+ToghoWET$HRz5<pdFv@{P4@criupo1}0v5}aNd94w;dlg0RfU-uDLVw#C2+ayu~@DV@<rr~g"
        "#jjcqVwQ_)3!azFu~Q5r2l);WUffyzNa1RH)orQN}6k)tRW@di*ZRTjcJ$}>BkmH+tE@%K1J!C?>D!BOKtqf-t`yUI_lmT+w"
        "do~J6OtJYUaMKxZ`=)e30m+8~;2jOIv!r=D`l;lM^;3{J2qYyNA~Lm3Tt|kweztK^$OQUSa<1Gc11c4=6wTXFQ54JUWUoJxU"
        "M<HQKg8)AcA5phyC&R~43vC6<?;<0pUq9DNcYOJZbsBF=4|MHr<a;xNQ<SEH$Gv}IxIwF+r~x~@^wC046f$btZ)EJc>)h*?("
        "9m$+I!L%F=bN&W8-ltk5HtPqJ?R-;E7iuDNyHRJTPL@Z|$=M-r#4CpDZ;h}7<zbax-y_U_hLr`<D-zN+H<9~Y9`v$H1N1CAJ"
        "TZ|LGYD2_nCM2uv8tHYBSg(l}1jw=kMNyz3WF1A8<|8wd8%`XcZENe^5t@EYKPXj`yhK%FoR3s3*;ftXFhbijs;YdD2l($kd"
        "4SU#m`oHbp{~uLY8r|Kww9LSymhTLcz#`HpHCYl)T^PBXIvnuim^1hkMvl>=WF5z+A?`L8devzEeb?<*#x*+*H|u>sH#evIg"
        "vJA1OHuvI6@r6s#NltX1o@B9*YvZaH7Bd{NB<%^Bcb7h1}Fg_nqgV?OlL<u9e1b#Cs9xnsV&1q&^N45t^0Gpu<evB*~;037O"
        "<ymhZ=LimEAvh*}g7q3Jo66BU5)IUL^{G#u+J<tO)$=)h<+La|!t6iINld0`q$Jg=s$t@<n`Cy|anwe4UPZAv$pMv_ub+CVH"
        "I@zgO>B=3bx`0-}rn`7S;%Q?>OGU6BqdrM7@zpZ6Le1!biII$qY)*z0}wl2{%Ez&47URU2CTVLUEbBXT7FY%9m@#hFGzQlO_"
        "5`X%`@1VZ?0*i~!a6HRVcQr28YsC2&bseFq1LWBZpFR5u$vDMml4Cj^A<JXEH{U+dqS}gB&tj?dVu{6kj_G)Uho=uTXFmP>b"
        "IhwX;w002t7?9a3~_pdG92Nmjq$g?`U?N+|MtJ*^!xu3|Mc<-<@glA(J3yOnMlS6>$5Z0001BWNkl<ZkfPuk8Ubk@qwPu*t0"
        "mF^IL=2v$#Y<g6pN46aQ=oNDz%hiF+*c0^}*g*^K0dBzx8|aZ@UFoylFMD*9+`68#)D2{Gy}Labx3R5NQ!ml%jy8#mkoqZFr"
        "29_?IM3kY%ZJIvPRTma?HE)Trc{8y@Ef9jZLZMH*$rBO{;LXrgMJwrVj78@zuCj7VK*3_GCmvk0SYjhc>I9HHm$4w2LMb$}M"
        "%hmMr+5LWOI24@7;1?cHKNo1DKj}(c~S>*ag1dbX!Vb@{#@*GW&APrd2=@!JUMq9V2$g6N7g>6X3E3yhtdXCQ7m3XZRhHL}%"
        "<{#(LJ81h(+D#7H!FJ6ACOd>tfRxU6n&>e)W=&J0CQ21h6Um(YEV5|aD#hrK@!!21bB>RS9#h+)YUzYUSg+SgmDBO*0}4-uh"
        "<olVJ(^XGNy^d^BRI<mt7?twEQ~NtLnMiF)SDI+Q{jz$PMnMo5RE7*3sUGXx-q(Gm`o>)=mU?A)9A+%?Jz#R{bp;K1&y9ls4"
        "?L9V;twK8c$;z_mn820IUKA)R>l6s4t%3QMba$agHR(5ic)LUcJDG;@H)acob_bF-ii&F)Js5ByBNCDWY9r8YDPQ1B^2U+*}"
        "tazt7BpA;2*LR80XC3zT(*g#=?8L{*7t!;qksu&bpaIn+y~HphL7X}iLY|NQ?(^<Vx!%+o2J{<}ZHqv^jy7=<`rEs>8NXiaW"
        "Z$=M)|BV?l#UEScaSYr~UXjz%>C<jE%Ooz-6wS#iZyKTcgb$`wLZ98MM*l+y9g?woKq;?!JkJu0eqC&C;I}rfeyofZ2^xpM2"
        "8fQpTqEJ0*RxP$Q;;_?%DOPigM~SK9vw|ifO2rk1(Tg3cim&MrHVtOuF+O;l;%H_Wo>>o!=qr`Lx&SJwS)fM~w5aM9Wm6%JG"
        "v`$CCARtU1GNcLuZEvXoPp>azYCpAZmx9V_??)ZbQeTYIGp@VfVS$;H#MG|O;NN~kx6dZx~x=T6ooPJEK!AKPj8WL62)@LSl"
        "uJEhSfkZ<rpn#H8eX-Lk#H@(xLQXi8Si{nBd_(>C$hx?IU9QRhQ#Yj%vL^u~_Pwr%8k)Nf0w-9rYM9IH2rF)5>vTQkqp+ZQa"
        "PBubi_S66MS@2@2<lp;-}&Nk%4tqWf7^(r%*jM+Bm)OVslvPLGfA_|Zd5r<Nii+Q$8Z_qb~K(`fuG*9BJV5*4e`7@V{n#;J`"
        "D-usqH<1GW1?LGGh*l?bDw2b5DE`<AF-%cB@C0$b^N>ZejFC@H=sI9Fas$Syi=YNa#7k`g@^#UKfcZwt(qg$UNY%5G>6I`w?"
        "(5Q+Lh!P@erq{=YC1i7uS60*iqM${TYECJrpsK&qh19wlx2Ta}RkW!4we-l^E=Sr{IxWsK2^z6=OHd&W7#wxTn+0C|_-{}pQ"
        "}ibf@hWN%R&&h0`!SAB-ovV0sVHHM7G+6JU5qqI(F6gCb%mPURW=S8(L>YD^jetrRl*<a+igCO-Oo~af9SUz)ZXfl`2~LHB@"
        "TO%`4eRsbIHwxlav}XjOG=1P=}^LU6eNY>I&6jjyMW&bTmUmy|1`KRIRq}D}>5YhyHWN)Dh#x5(GFN#dtgePL2&!n*_k}0_f"
        "I2Q8f}U?CCX$VVYQ54LVfZ9GS|YGvv~j+~C;rj2pJe<d}oRA4X41S@JxX@gX=ORNHYxNm5-EYr*bp#X&SBBXUA_u%|2rpO`6"
        "qHJ;{j4vU7wSf<acRg;mL_!!BjmRj&ArANeu=;ciV=D>lt+gRmQF0X`gogPmt#RyB8(*bJg5>+|3bYqg>XgtN)(Xpy?HH<r;"
        "SX!GcIYi_a))lT+E3Aq_$U#@u80ER$yQao?JeKoyG)asrv#xPGOYne5ZfYs-<&y6UlueHZNA$d7^nHw?o+z+b6oqYceUBs`p"
        "=?^LiVEwZ)W1y(lO_B_EYeLH+|vby^YmcfZu8aL4)1XiEd0(U4Wv{#kt(9ZsE|ZV(-Dnbqg}kj)zAJ0*~_0}6!b`2a>goLt*"
        ";EtWo|sq&~#kWS|Lpg2FRc7LJL!g>du!d3v%KRqdXRx%L+*2a&Zw&5RYPHvmW()ja5rZ2iwq5?~xr<I%%D$Fkf^^N@SGCf(}"
        "nl$GBRpF-bD?;Tl)J{0DqKe}RvS3!MDmk5RWd@}q|sr7_OS3abVP$5TYf2-%2j?})sqI&5pyS=;dM-tB<)UAN)BdLKCT+pu^"
        "avfH<t7WWN8#$|w$wqY8E!hb0uZeB#en3iG5K(o|DC(bm=dOSFt;=3O`#KSW>Ri{RNW)`Rgsun03pk#S9Q%YUyAa^2V7D**F"
        "P@MyH*`sC}O3onA#<9?`mJyanHAF!Y)Z|YPu?t&6m6$peN>PgoMkQ#bp~|wus$!bcQk9JAh-T4)6UxvvZh>RVq!x8;8~V{C#"
        "qseJ4<F7j9UBnFMPW`Su?AjU)L0ZXu9gMLx>0*43e0kaAS_?GRG7}or6>8_NqW_y=(u-W@c1)KaoW9mcNY|;Xm%9&w_Ffw{B"
        "DR?z^)BNiQ=jd5=O2UwdQ7zju3Hi?iwU<j9EU$*%TOM>Q}5Wxr&)WkL7r);G<1&x$3c6hjuU95R-glDNBkEkH&cPAjD*BK|@"
        "<596Bg2`C9U7jANOH0Y)qXHsDk-#Dp>}W8k>S31mp!sqR^v5~+}c=yO;x>@dz5`wdn^_mpBc-l0;o4zc6Evn=~<tRn~e9ojy"
        "+J`B`SQa0E!uC0)RT}vpG+M-%tVe#@a^u<@0WosOdCMe5ur4*Ot5^dL^n6GjC_yOu-jlL++2bty%`Dp55+)-!D(u1Ua<avxJ"
        "o+#)Qc28a|X&YgHFv*e6NDLUESl4K}P}zYxY7w-RJx|(Y%4Z_t#t?V-_@jsT$DjNR7gxW+BrI_<o&i@iR)1aKr$7HG(hvR+C"
        "!hQaoIZW3Apb?(DLC(g7EzeXd8GTLeMS*AHPY0ETz8DUY~STI^j$Z<pYBt(ei!LVTFec9pEN#%>4sjTw@rG4i+^7U-d1}G?q"
        "YOYnnKz&(<DPaiji{Wl2;Qo824+Wb&aS@Bt1cmXJ0!;*m^|xTJW~D>&Rylq-ltz%*FXhLW;VUXqIc#O!tLjv_Yf@i{#U`?%0"
        "M+=ol6JiQtjM&(9!_E$N+#e;uHq;A_~SY&)!K%2~9i8p88*$mqOr|D>}?$J0_;DaoTzh{<e<ESR7#uMoFfuu_Q^s-G=+Z0?6"
        "h2@x7z)A_2zn$BixwLn3@6u@>l^@MEWH*J4BthzsVjGy){Pbp7cwrWPT@nXYz*YKT><uM(ZK;wcAKkw^oI>OUOr+D&^6}A=-"
        "aCma~M)bX@UAJn4BBV*CbWajzNSP{+fwG&T?wEg628g}pm1I|~3ez_&Fn<XlsZ(mGh}X!LG_d)Qatv7^9MNTAt4v*15V4s~m"
        ">fXH1B@^Du~DE(HV(=lishVhjIWDM^Mzw<$RqRP=V0G%vnpKsj)syAs@f?%!HffiSh+?A9byi;x<IwKK>6}BOuISq%+iyq%Y"
        "~JA#1Znz6jj$Cot_|KBEMZCiN|U!SF_DhA0cCd@tm}b3bES<f+mtsD@U~-lN6L?z>%gYCZiBdy+pAl;s*3gkye2yDJhF>RE$"
        "+4jER_W9j=h%J(~F(bs6B%Btg=&Xui0_;>$0vytIOvQ5s=(_6T*7ZX`O|utgB2j@Ds_omExx{4Bs`it}Lat_?Zb`#f$<1?J{"
        "|ixv+Nup#$k`1mk=IXr3dT(US5XNJJAig(z`2<(9t;?Yr#fB$Ev@;N%TG-Cr>PE4iwY@_LyP9a9Eh=7jL6+wbldNbrG)X3sc"
        "XhEN{ygEctMp(0zM;PO>3$UnLtV*lo)Eo<qAWsx*#0pR<Ml)TR00B>uZ96J*d|J%=5{&nVhV&6xs@&XtMVoPh4D^mo_%P~`j"
        "x(GcnPkQ!JVIX*{i?CLScAINe4j8(k;PmLfh-9y8Rgd3V8x0(YiP~|f*Y#=Csu*U@4zE}_#M0xrtjve=6n^W{`O8gWOs|FG7"
        "_F&UgEt+5ApFQXF_EuI!+#bv0}QrMRT!Iz>tQi(&=fCAZEHH571{B#^Y3JY^RJNr)gcTQI-{&KE(NgNUot*x-UejSUJohun5"
        "SHGh{jcO@1YvG^Q&nEY>SI=d;r@Ibe0&VI>|JopvIrBp-(enKJ6hk7R0x!kSia!XSfbPNs<@)8TlXet{vvx*zo&?AvI!cLb6"
        "1!GaSat8{Mq4t-srUeB>!UZ7Z<<2WkOg)2nq5s-9hi4@c|a?(nI2vr}W<ibo@pg2d|#i;vIfo<N0D4R8czQ!m{FbPT2pQELi"
        "Y?5G_O;Mvo%}En9NT}}^2Ph*3&lO4{Xrqz1ziC(L{Map^>ne@$K5K9}e}$umV=Vgu#d40Yy1=N<kuF<2nC1BS`B!-Lvwzmwc"
        "=EkJLi+eS7)P8lkp)Y>idd)^kusHP2`Q68Am`Gd()gV=U*zQ#5NKRGxt9Lc9kMB-2$lW2vV6y}VmghHL|vP7ggH2d9_in77P"
        "=lMS%@yGgeE1iZ4_-+;Ur7&a1x_l16^$!AvrYU=2T@X0yJUdQJ5IdfE$gI=(lPiF?38DObZJ+YUcEzjZpBfZHaU=l5|E{n^V"
        "Lnj0*{QV@=&*S+7MFZDXeUV#I71PBujsp>Ar-i@91Lg+YuUijb<>hY}a&5Ghq8EvimcphN|uKGAthMnF67(GgjzTjQV!kqc1"
        "wjTRgu@-sRNFlsYY6`P*d2%4HPn$DL99a}Q7(vF%vN;?rC5xpqcAZOlbBab6ZDY?LS_KwEx-n<CcO&S?*wK&>P6w~)eHD_0G"
        "a1bINPnFjD@_C7?MW&REfJOS&j=RzkcuE;mu=s@co{kVx;StW)<hO7E4^**Rb`2J5YADsH5h0r#VRf}cu__P*l@!XE(q^&1("
        "QJaBeSU#FO*M}Cwn0^tn)pP#qBzADpM9l`j)dvHV-;tJ6;t=*M0UM2nOJb5D$B@ZFgOdDf~B9BW)qEbre-(?$thEXFw^l$cP"
        "9hwGOuCw?a?x0@U?II!`$~b9NJcw?*53zdWK%7e~X7S=#9A10&|GfCV}omOVyNK{S@sl>b1!BZ$inv{@hUR#0e8?hp^Xp9Wf"
        "eT)sTOv?h?KXYTG`WR<|AUAV3<$$XVo6&JiwNVsiN<!qrPWoQ{#!CE_SWnz9N$M^T?6sT+i;RS|QoZdeQ;$KRxj)UpTx7K;V"
        "qG{htrNfM^!7_W$qB{uHc7R!36wL0!o^rT*}zh%gZdUABflC04FL)i{4_-rul`c6hsC`pZ=dydt7j&5>-EXjd@C|!xuxW<<+"
        "eu)?L3Sk`LG|w?Reu_Sfkpw9!R*KpRzE$hj#WN(4*Nq{Km@^Js94?7l{Xh>xdaX=vZzh?cw;is}zJ-Fb`(=%+?V#BJ9d!?G&"
        "VMlY{bRPz?h9P|c7@l?3l8tjBOBA3GjOtR1NpaWQS(h(&i&tWYnv_;uG7jlF@Js(80NmsfVXx)2t5FC92p?EYx{N1?@cV8m9"
        "MnaJUlzWCm+9$_a4|xC+|hYVgY$jz!zUV#~06E;c~T9<UYwp7^fNj=YR771FNkKC{5xrgyd6oB7V+!v)PcFoF3{y5iv_AWW)"
        "?!Z#)<YGEr`zEX0GEjC16yIAgGd2;*bxRrzdD;y6!moS$jqBr-s$fK|yn5%;lJpG66Zc~#?lwH6<3Iz7Upr^h&PNCv+%3Dbs"
        "3Ift%kEH$L@#{bK;9r8KVvcj`PhqUbwhbg)+7m8Q4)VVP(+^Xzxadm|>%fvAvk0a|kp)LudxFE#Kb&a~M(N}A<C6Se0+zOLX"
        "h)`73w$mb|H{3#4wdVYeiOR?aF~`iKnRI3~MJ21zp?Al9(^hlS40#Joi>V@AGaGuAx@2XQi3kVkUAk;mh~|YVBP9yV=!YfwZ"
        "G%x3<7k><I;IST?Yz{p^Jzp)PF}{ENNS9#8KJ7Im}PafR$)IP<})4FJ_6P~@N&+@Ee6(B5n=+e{D8y=VkQ0cBXmuGzBX;LS_"
        "LF*=*)ZFqo(KBIIVyFQ48>Pc`fR~KG&~O8uuI!bRZL}$aF%s*N$(w(HZNUBKvm1G!bd<C|Sn@6C>5_*=$rCA0{BW>uNa}8ut"
        "QGIzkp**Z>=HJv&M^XcxCCa|T#k8(Z>DT~H}!LpgC)$ksw*iI__kqFCVs6~-a3DjLw`NhUL?(XXoxVVYyUTxbpA+Q-|-s!1Z"
        "SbnY9b<CyYO$0EwFFhsD5>{?@}$0!@4ELtRehoq|!eDx_-|NNIopZyeP%_Wkg#b|VftUs1>_tPK$6mgnJ`;h@aT-Uf-EpR+N"
        "vg|}vARc8{*EN=Xhw-B)`11KzxH@0sle4EdI+|jAd5%R@AYXP!Bdc8I5>M$27H8$7NGMmNF~3IGlc2K3ic&$WbY@k4%<M#fS"
        "$2wx^Et-dm?HjIty;XAR+zB59Su@k;XxQ-u_$r=j}`j1#N&VQAMo(>1H2+c7G$Wn1`u(MLgWl&qY>(Ag=)3NaY~M5hlUgaJ|"
        "{Hk4Ii>ZopW~Oz!}fL1f2Y$!-@ROoHFCUa)7!|+c|EQ6K6Mkh8w$jkByMEBfEO%Ox!%4q8+)Xb2gB^!+@2|5&D=rsqLLTTM>"
        "rrw!o^{Kzn7#>=Lz3B6I$QD9I0N5zuj`Yd+A*6n%*S>}Ef5POQ`V+-+ya@6{Xda#J^xJ@e8ou6A&ECw9!Q2UL34{euf^)Pp$"
        "0i>rlYB6JA@`3u&vK2Wyf)zw`5V)nV_HBsPTPu0H}sN7U=rzP1*S?yE8hPHoK<B#7v(?T(u<T&D_seq;g+I1l=04H@+H#kl@"
        "gbyZoa59!=467KG1}u%|vKcnciPL4~!k}~vfopR#Bw~XYQNmjrVNnID-r)ixXNUkY$@(GFem(juMi)oY`YI^Vq#`pbCg7sS)"
        "o8mtskf5)o>4Hcp*(*WW4Si(m#^t#F0MVwzQxt5Mar^i33J+v<UnG|%DX=7pR`l@>IRy(qT%xysfIc~oA>}Lu&JCDk7nq|<L"
        "JqmAQvf?iggtBBJ@-Cqvzn4S8j3`TE&Uf1rZ+1j#La#Rt-w(X0^Ri3X*0BdbNt8XM3%``8D%5X*dLK>7wwqn4)N&?DfUUSD#"
        "ta;Q#@(^4!`-QDLIOa;~ciSwYRB-q2Mir0U^oj~ow+DJ-Sj>0T@;fAS{RF|u)g(+@3T8vQOCI@6md-beHI9KThzJC?UVgF^u"
        "1m~DG13=yx};t>w5Xu}~fr_R*y?LRFyDHn4V6mfwjg2W%EAxyBRX;efKlgC(AqBn$1hb#&(idy_H|HBX1%Nt*O^-2!egQv%c"
        "M^+R>&f|am%LPu4#(3|^7$--D0xzzB%kw#2Eo=Ph>KuKXD?M)F!pvxdNJEp@X^Iu5NsrNTfz@X}Li5wVMDpw>I4NIXiV86is"
        "wTnWa*f4mEu@SU$3fp{4Zc`hA_-eLe8q~@m&}e-STQ5fHYke@3kH&PfLDtOT})&*Miz|`rXy6VON>}4PXwYa<U}TUhO7tH)H"
        "thnJxm&ilv-XnN>&&sK-mk*(8S1s3<a18Y0wn~svy*Pru7PG7b5NFqOHs+xE-Z9{vL4l-~&YDgUn8VB*(I>u~=MT)%Tc8$9V"
        "kY0qU2F4f;q2N0JzB@8VugUA1U~rVZyhH}rkcov&}3ap)X{Et=}rwOwr1CyWf`GY`i1;#F|r5nFAAR4v#7SdwxgrGl#>tN!V"
        "T<YSllBHxf)Kca~}x~4=`G>Et-Q3td!!E}x-liiURCq`7@b@UrEFT~_3Th#%@98PmUUBKhMmwTseK<Oqf11CC~`$ztr`l0^l"
        "^+m4%<!<Q{Ud;WRJxp~TKEr2O1Zz&e?XykcD~~wq`mnID<;=7!BDE?h_obBjfKudrg#C4#dx|f(dL13n_>(_;EM5zpit*Hul"
        "SwpI>VuQ0mYC+r^cbg!IU96@xB!I>@bXo~Qcd#+-7T>TZ`YU`8B<1dE_gF|P58SkPOvO0R2&>NHJq5D<i;3d6sJg1^VFL@z>"
        "2FAFP2l;=djt3-07*i);1#JXNfKZ&x)0llsKTL-?gSeB`J)$!hGJ~bgUM%rbQ-wFH^YIlFOr<Kl6qSs^9*bj%1WYim0e3wRG"
        "|p)L$<<``+rcMj4EbrQ8A1agJ;f+5*}DM^j)?G4h+Dpd(Dbaj+;96|AzZUkkyb29U9LslsmDGp5O`NWf25>j7$>K5aOu{l<0"
        "OiTO5~=TQwOiZ?m`ZI6N*iyZH@Eh#SA)0lQui~CWKCYd@q_=LwdGwPOk+lexrVDQ0iH#*s2z#OzK(EFw|lz&)98~eL*F<hu`"
        "4orldxwUPBi6|Ddm5%APqFuR<=7z<wU{!lQ6{d7y(IM_CAymhChKENp98;f>dW;Q_&wxkandUl;0WtLzPp7~i|KSH1yG|r2*"
        "WcOz)^N<I-E`)vIFdxlqO7ne8tK>(<)Fitlyf{7g~-Y;@a)sS#{8%M4ae0brn49)<J>mL7`T|f#DWU<EIP?zl+_Yp)L>m)Vw"
        "6u*wRm-Pjx5X3^);$uA!<t7gj!qqHe6>dbxx<0DRc5Ety=^gvNiu6wGwX4`v~D;i8WtK^v0q2u1Vge%3d7aC_<j+lAPf=HtR"
        "JareI?_Vhu9q9CzJPm7`yUOpT^E6Z%CZ{|a@Sp$%Q8f(2HRk*P5wTCPpmrSIe$SlUiVkNeq-F6Xpukeb&(b#60{;&_MeX4@T"
        "`!<3*9TP@?3LN-x$fAp@76GabAgOf-guQ#1ZDQ&XCRsEQW+)~5M6}@p^K`YrQ?k<v+vy_v-0%i?(k83tJ^>ia!J>9zL9fCm~"
        "cyEdlb+qee4x3W?awvKI4Ts!6N(av)iP8~uPNI8n@0fXC#EaBhpyaC2<&1R#i?k|e?eMSI-5*8IQszS50pg56i3#D0=k1Zb!"
        "Oh!zb$%Xs=-ex`We-xj3Obx{{J>%%ISzShmqxU&=os)11d>Y%3nn7t3q*3LSIJLcHKT6ZrlqUh3}5lXbYPgEr#d=wwd9Xg6;"
        "=g_o1JuMRxKqi=s3A*Ahjs6!9v_93@Ss9v^X*;U=u!zS-sc`RvlgpzMft_VOHXr2?^0EqfW%r3FFi>$E42LA<J{!RC>YWaj~"
        "j047uvrqHtI18R@(8yu(Nk{$f>OK|W6(DT0$68Pi=n6~VIP{!qItlX^D!9bpq=O`><vt6GWsvqfn{4()o=SzwA%S0Uv45Oyc"
        "0C^E9YOVRBYVi>skZrc#q(%2kyMBvDYSoA?zlmSXLoG29K9ac^Z9W!obN-e+9b>2?W;r;W@*+JO#ZX<f)ZBuRN76e<kw|CD6"
        "i9<xyHpShY!pHEoTH7Md4Qx}9MVbPm=fpI=e2QG3q(#?ynG(ewQP_F8LSHU%l&ARQ^bCLSej=^Aq6zV<XANc#Vni9+4OyC;o"
        "w#TO_&<DLmAuUgqFj(;%0(jM8c40XB*450a9;GNg9KfiV~PN?q{necCH@Lm|NLL^v%mV!=%4=rpPWYc@c4bSt4ln8{tQn({8"
        ";0+IA5V`Rya9*q^NwoT%hg>WhrJyV=Px|ESFbW%P1q%wv}}K7@2bp*d}LzF~zw1dX2?$iD^n{7AG^o)?s=sQDGoYGgt^@^Kv"
        "NTv!PzJt*!T2hP=+PE(;WmNdl?zn438F1*VmVR(2)MU;F}J{fIq_m-zml{ZF{+3ZY^hMWB;03ZiqW#%J2s8~~yr4IN~ijEw*"
        "x>h8xjdgC?w=i7<DSzv1^^_$1I^eL6*+ih>=osNLTMEZQ&8`LIH&ZY73yqGxeiFnfbQm$7ooq;Yu9!0tiY)u&P{?S=e%PT8N"
        "D(2^I9=O0o-9otLQESdR*W7aY12oLgGCx0uW{$7lryR9lbN&5&*dFB;`R7aQeHTG=C#!>yPL4GrDat9MXF<6l@x~Nv-MvS0Z"
        ">PRw%{FD7-3On^()$lOq}&v=Ge{XezLRac!D1q|lEvzPl<7yKHy~v0JP1%C)s3fMB^!3L9AElKJh2v-M0B?7o%a_+UOYNsBE"
        "@pC={OOH2-)O~+6HZ(m}k$8jn0dEZz4q@Jy1<@YxitUO^+nu^BEmQ;;%6sXp5$wBPLnF6N};ylgUI)#)Y!Fib}h%?)TnE)XO"
        "EwtIej`)Py#7xmkXp&;kPB{9-PokEFomx>5?WrxO~-4hpr!go_9H4KL@l`n>UbXaNdM__MB96u|FcxourflJ`f1lr2)HZ$M{"
        "^gM@@ydTb;F^ZG{)j^#x3ONXs0{;uyMWABEuHk5*}^~fWMHnE%5BvDMPcgw*u;b8JvvK?oQk8j?CDIrCduTfZWi`}$H>HfKB"
        ">b_o-@3MIXc0b5{V|NuXZ?d)KFcJ0es0McdpVAE7BD;0TY@P{yVD(=bt4KrIRbgQLdV5x|Mk30WYqnlvE=Mbh3NsYdD?Ls$X"
        "oT@3#Q5k44@MatO%nx)4aI>gONm~s=!6N|z{!*?wSeVfg^Onm@-*J?Yck5Fh-K`u7Xe$zMW|LaBJ$a)K#jWlvPSdr9ING5$c"
        "oPq{QU25I{zG#c!dcokLQ=-hfSEW3%JIzbx|X9ET3d_Pq11y3K-d^k^-w`&5fM;h-;0_DDIIa38LDv4$D=6tE(%FCo@bZnOc"
        "x>PVqU#`bthyJ|4TQNP(&j)$4VUB+@aXq>)ipwy1%!D^=xC_^~^c001BWNkl<Z&cKP!#?rkMI?;BBSVUGV5mCXP&CCO8O0IG"
        "BS%J%ompDC|0H;qedH4~!KF7tX#-eNyW)n=0k5Da%@K{AN$Aot-=uGpT^T@6STM*XP+fG4yh-d@Betk1^$k5c=%yS`cGC4Dw"
        "wuK^x2_Z8V#W^udt6I6O(KjSsuHGL4Uvj3oc`YS=O(FL}^dWKxk0wXxMkdTIJx&qdP3Mi7v#Rb9=A#`>nD!-ST*BlG4iRX_?"
        "cMB3>Z0)a*KQvNXLe|qP4Emct)ZItybcEG@O+qUV{61(J*iDBes`lBB4zg8_8h;CxZc7>l(S;MK}JPr*r1p2dQIN4%@Og@2d"
        "xrK!C}|pXBWn;qGzl{$K`|7P{_IBB+HXG;7O~B8cFy>fJ?OsvNyfSA=_*?u6g*nDzRRd*5H}MO*vdvxnpm_jgZZq>72C6*%D"
        "3Sk!V;PvUeuoLgN~Q%oUO_yBP(%VAeO%9%IEEA*$F?Oj4X?7Xk9v%p>DKrT!C9zpf+t6sq|&3B%Ha<uH?SzqJH0NSk^)l<62"
        "NI^*I{haJ}Hk65A;Qf7l<#5N@fRiiZuOf8!W7HQ>ehqj}vhxND=lsOnAl>IO-**9Ki4&U07knpXib5b*6cQ@OvrA77wGR@6)"
        "8-eCqVjf`{rUU)IS=}qj9@`*sd7|6}A#plb6kBD%0OePB^uKq;iBNAmx8S^qag!f9`NMx7>~)ND!*4$1br_FSnp2wD=IEHu#"
        "I%j2{4JbP7h5|zq{DTi)pH~+tWcVwsB8kyXt`o;j^(V#l1%bGA?Gk_W5_G<eMOmui#mk$9FLzo#dn^J)cdg~(zU9j=T#v_#e"
        "yI=SBcOsmXuDZ)gyA8B}xl&AyL)1f(erYl6GC+V!2*O=PO2vlhFiio1<!KIf})LFR@yDhEZGK>|}zttT4ZLh8N2#%pN_&N8k"
        "Av=PxgWx`k<iQ8q!8Q{D&2sBBD!hvLJOtzf1!Nzl-FYZ(+Lh*N5Qncf)Z*~^zN6+}LIc!u{L9Ah$L!B!>yYu{CJ$as6Ik~}k"
        "DJYrkD)OfdY%ING`iqlIlsiTH&hV2pB)XKt&x7KR}S%8R}B-hq*g**WskdxaNn6F>rKmVWq2a?Ah;mIHU2|oDaKgG$z57q8$"
        "*%Vk^wTReS&pBcqW!fN68-&cp5U;r}1kqj~R4PXF8(BkLVC_ASJx7MdKl${#_E`lI&cTs?#vZ<r_E9=pk`s}7fHkBiN>*H~s"
        "K1LWWsm7Z72n)O9-N-y(W9~2y~&Xg)d*NEfy+gQ#d3v3+2E2Y3^(vMjXUN7-GL1+)jlNfx|eb2z=@dS{13|%+2?v=hKdfMFe"
        "i1HAn?J;N-7~3P_%iji>tQhWn3{*ocw31dj)yxt_QN0#qbIUUb@Q5RB@c%sUy0FFUCLr>??D;_^rsJ5v_8of3<;*)gzK4)KY"
        "<5czEJUD>~O_C{XB)i<mq{_5LGVO<tM}h?r?YR)z6B9CXYjQrgNw|EaW2m>WoAldE7v!Zsigd$e%_ZHi5mhj+jT;L3qfinKw"
        "LWajCrS-9)VrpZL1S8~b>Z7MsaI(b74l2wkG9xqc<D#_-(u_Mog&i6E*O1?mXvhfmKv{a#+YEOL2ranMfS-(W-QL(pN#vYyl"
        "E-sfwAa|)sZqPK3z-hm6ode{3@v3X{uu;fj1)U2y87fP6vJP$ukq7SK08PSur0m@=&js_TNzW$;DYmL>WZO5dq31r*$t412i"
        "=IV#(x`Kht>Vx(<a+st$=`Ete%>AIcGG<^LZv;)%E{b%B<S2yI@&y~`qZZ}?KKom<h{2NcfEy6Ntr{}qhqAjRN~f*!yF++sz"
        "a+nd^DTjyJxvli`=jnfHA$ub%P5x@8RX;IZjV=WMeD%DS`@Rutdc47>Vk2fXO7qC?NrVq+Y*7;nFz7>}Z1de6C7b(jiETkob"
        "?t`_#4T)DJj}V?3CSF+QGPGy#(S1pW6<5M6zU=+)2g`CtFP`224_1y&UvJ$Q=8AAKT6=hIKW#AG}})s`5Ik1&~xjNsjc`n_!"
        "`DezyhHBy)$O-5K;alPu1=ggb{<+{KqOEH_xFkh|l>eVY<@1tps@N_1`MbbZgt3JQXw&*$stl%^BpmSYHggiUvRP&ThEjLr<"
        "ap{vKv1J>IwKhDWa;q@II2|M9`w?NQ*O;Ukk~qRRsPKyIp_Z5U<?0GiU*S9d`p<BD`dI7!idFf>B;8~ZJYr)TupylrF<Av@9"
        "8ZnOt!T`AbKy|Abk{N%`&+bIulG}aV(Xhzs8R0`VYl2H56g<)_`@QNn5jq-++zX`kwn-@p~<5FCzA;tJUqpOs?`9d6X3y#=`"
        "M;h?qpTSjc-X6%9w>pFlR=I^J?f#aqs1i=Q0nSo*TH!TZ+MUuJ1c%yH1#!?yhp3=~b6e)*8KW%7|1ey-LY0#urvd*L192HwV"
        "pB2K>C=t^g_=(B&hq-DpYNQ!CCv^{TcEVyj-&PWRNwW{{tz_F^iwV=aFm|Da_Rbi_WetlH;2F#lp`ahI@~(FR^GMSTi1F&eR"
        "fP*+5o813;5EdMNTP^g)!Hri!f?0D@Q;3C9P;zDU5=Ckd~bZl*8$xnk`9g4;qEjJ_xu%<>1ktFqGGiQzHQ$TSuw#OiY%{d{K"
        "N@6tWqE(%%BL{jxO(&wsizqL)U2j?vc>*tq-c*bBT@3hIUL%X#=&F&(Pw$!0Bc)(1|CwYHOpqYgwX}iF8%QsCwOpbsYemvLB"
        "h!vD$W#uXFIA<kkgw$84dr6ygCBS2w1}~is}IqZL<bq~yOiyqtVXS$bib|Aa2FeXH&T}SDZhP3hu27BfzC5$t!qFp6pT^^T+"
        "Bqyq+4u?##X&#y-)?AzL9Mw<bC{tgIzZ{Seu31J7Yxq)gHkjS#{YklCqgekQiEE$eCxINDa}o*0H0dsK!Z*)9FY^0@s-1=?G"
        "6wfl~@x6Zj@qm2xTmhjTLk-hc0*kcEqj607wbU0<n+oKDxeSfJ~tSQjHS^%{8`;lc4t=-cJR1zx;*DV}QGv7(oax5*JpC5yq"
        "BHf(BqeD*$4evfQy@mlTHcy5|UDWc>t-v5*TfM^`y)4%&Ge0A|$Yxwc_6r;0asqQbU66tt~Y%;;+)wz%{rW47ZT&)_+uPA#l"
        "!+1PJ+pa{fAYY3?I{W$N;~A2C0>lfPUtZ#BzQomHW$1q0sJfoPb;(|G++LDgs8Y!)CQs&f>npb(?F|g#rQet$Xn8LU9phaSQ"
        "rEDnN{i=L1s<OsVLBQE>lLc?5<%M{Njr?A8vo|QGyL?$0-t{VPx$MLm-x}&{}s+Y{vrP0U;leN{lUM%7sVP~FmeH~1@Q(oI4"
        "Oi{4g}B31p(U6xMu7po?hP+2JGkIHcpjWyKge_r$ns2k@jF9NspegEkrTVAP!ojQ6#5}GAbNz*<^&6qPoX3Jb4r$OLZAVTWZ"
        "$i655B`XW3Yvq~xCE7$L%!R}0Cd*nHaVDf`(n`<f0i*#tjIF>Jo&zGJo_%nv98{)*_6e8A<<ZUxHv*2cZ#UMt_lJ!+kBIJ|k"
        "yjAOUGb9-Dgw_h5~td~rP61{wVL;0Fmd&`;^%f*6zi`9`nL(J@+NoXk(#>^bS7qEA7YEo2^RoU_oW0D#z#Z1J<FfT4H8!3y3"
        "<ST>lc`~|49Ehyi5Dd7z34Uww@To5$Mq<v1sPgXOD!L_4EX{ZP1i|s-cv#w7&29NQR_tsihm$+d&D=(}W`=0_$`d(@ZXLE-9"
        "{<KxkifJdbKyHYAcx>-YKGwkcH|;Oot-$N{s=P{^msF?jBKgs5n?)_BELJ6fYp<1ox>JR3BqJz1B59`_N!#{LaiuOfLN5a<&"
        "g6N(OGba87J4CH_cniY9oFgJ@BS4)GCS|xH*rE+HGQbJr>a>oe;1&sjt6yyp6W+<m~@0G}R%HEC$&(Mw3I+<&xv?m<g|ov)^"
        "L3amWsKzcFoO0?u4$%^6eo3vKefNb+4%s2Y!<epM`yXBi%x9AlKHD60-peuAQ^v0}v^TR2dMiD=j;6X~3tNAh$m9mLsqgwdE"
        "<R#ugsxJL0_uaQGR>lzn&x5=_amR6-PJDT(;D|UHUI{l&$%lRBpSR&;*5C%BEy3~7<o0DOrqAC_5Wl^dWXG1}21*V}i4M%;4"
        "N23^h3S5>;%-01v66sZtRcZ|wojpbR!vqiGQxre@F}m{?Sid|+!%BfE-8qWE1_(-i_X&cmN8PlT&nuk2THt7Qj3`X8n3qVC2"
        "_{)0;DycZC;0?di=}iS$<>{&*V3H)@lSp#-Lg+Uc!+l0sCb49kzf4kQ+)S(KR{j7LcT~@@m)z2P!DoQT=P6BnyEJ*FiT9Ejl"
        "|0a@py*wIz`2*b);IGnN3mPUM`VEz|*Wj7A3gA8qdG@CwzYXCGz?b;|Q2N`GK6?k_&p6D5&PT-ZVXqW=E)(yprB&8Z4F!*c{"
        "sTI_7yr-i(*U5W$cn_1YWQrUKKYjF~whI>_K&V!UyT<Kttj*T$!#vCvIxI>#_m%%a6W=x$e(Xo@9{;~Bp9-b1|q6v#O(N|*X"
        "%#+MG*m5pDfeu@3n&f(x5C5J1p?w{mD)0=sCa*S0UV#WKhE=_rW=fPl>_qQ=bh|d?P-u1m!yJ<Q(>Nuj%$hA8(bVUKOtFR3z"
        "sx1ectrH{7O9l<)YKd9KUd7xAjf>aH8=^16YEiyFvvO7-=jDoM9;Iq2(!SZTuV;@~2uLHkCJ7XRRqB<;9|lY2kPWL}{Tjd{1"
        "A6_=drj1w1u=>*41=c-z2Ag+9T-O$Y0@ELzUpWz)Mn0&7L@^Rxbf*68FIh!+;bhbzTd7{jA0jVcgr(Bcl$azD%*)*U)&KFeP"
        "nS{gt7PFt{9z}NSg}D94F|8W7nFfVBdu(SdDVEQr5OEsSU<<A53w1FW(XV2Bb<VR##;uXp<2q2NYNCu;-w)GG$#`%S~=<f1}"
        "=_WX^>U66ULB3{NJZxb;xF^xDWt<I#(HcnvojK}zGjBS_i7zJ*3<1(xkIf+e*<<ZGe=m5_Z#vXqaYGm~WzlI%!Gz;~XW;biJ"
        "G0~6rId4w-N5Ad>DYhLg<?>{-k=`k>(ss^W-B5TfjQI)Xb2G=x_V^F%%aZ_#a4dp;Es}Q9Y^f0ZGQFeh+4Qvg^)Fksi><!uU"
        "R()QwK){e7rRI_h+0l`z*two^6XQ}NUVj8kx)Af{HPViHiY+p#*T)U`-^ytdF3J#}pD&PA8J_;Zzs2mmk8t%*e}|Vp`fr$@F"
        "EC-RR>};Ga|M*t>0+vq%ShYD$nq(Ybc`@c5m1EKReMXJK!sn?M!%1Qe{~}1=y*1`Tr4nOjD;?eu0hER7RjtulnROET##rXe`"
        "G+69-0DTir{LkCC}5ko5(roL#&aBKgabn3nQg212zz6R~LrzRe^EKc4X`u8(`9~BEG=#mw%661R*~8ACGW!_C5+qVXO;P&E?"
        "Sum4fNg<dt048e5ZzXs{a5&ik7F)&4%`BHm#!(dN6d0#~S<r5-ot^cDHnx+zpl;rhiO<0Y67aU_p;skAm76<%NNXLNF<cSjE"
        "^1SaJAu_86-aC~}#Klt!HeE8G=m-83EWM-%?6He*_O;SHuv}J@s3I?_*5g$^MDM`CHbV(E+^05hPSfN@hUUOn;z9_=+bh_!Q"
        "OJ|Jlr(lH~@wP@nN1K}!JBzfX_FJOfVU#F<;k9TvPJ$RSe(#pI^h&><%yKkWm-^n~WHXhoR)oE{>P^>Sa(t##e_fIm#N@OUD"
        "0CcCq-Q%0=|%_6eOsSZQf0LW{YHcG&ad`PH7_>v`}Lhi*Tum4>rf!aGKD@(&wt08jo;jK8x|6ObDy-M(KF;~m?<i}rM1XiHp"
        "~foV&e8<?8^#m-80Xg+8n*-{tZl|!_9y*kk>Qf{E?^$8}tT|4HULWs)`CtX?i~#NE@fhU#kIXm?WvCMjH-Ti!l6kb8zF0b;H"
        "|<KKSmg^2@k0mTIwYz#qF|9Iz}w??S?(fuf_G>#CAk*UF9d&C&L6h1od#mcxYKW>ZDG6#$W^N-RF1BZCY~aQ(?2zlWSttYox"
        "ry>wZ{sICh&brb=z3%>u|41e^8A8IJ5$@?0(d<k5LFT&Ru0ayW{G@2rGNq`sV!Cnn@SF2i(<0*|}q%oE8V^pt<E5a0=ij(L*"
        "^lX#Wpk`X*Xo4k4_3IL=g6Rz|5$rLSq775z6Owi;JHgN9dr?4DZL)}pe3XHOg5~-WX}v(Ox<b9ULRGYAyBNnuPmtDh1S8CjC"
        "wThdd-(2mAEWux@1eYSCQcEn>X?$bc=ZxL`SFkN^2KwJ>`AGh-jo78ru9XRvr2C|zC0fy8J-rfqBMqDhy`E;C{vfO&Mz^0|F"
        "IkkI#SFskQaA+dbTCc-{OpM(@WDtq<(IuhM2H_tNjpHS#hIk0&)8&1C;REaYLu>TTJw=0dqVPaJ}v%wj1{~>MwtRU%t9RI6B"
        "40|MtJf*?UjK?<v|sbd(t8G}95as$0k1RRwKuk9OGBJfYh=WW(=jc^Pia-kctr@??hgW^6N+5Fx72te3|9O3aO=OwzJg=pHc"
        "8PbdwNviL30I2#dNTQ2eB>;z9vXE+)GM;VY3p=p7mRJ3s=gzBmjr_UGD(aGa=q{!~Z{55cnDF-_dNY5`PxM4HH=rar;YRC7J"
        "dI6C)im>xiHbjbQv=zJIunLi>c%wHdbEHj*=w2)xIi45iAb|}!{ztPDeEjqT559Mz@1kONC&|UC<rf!AoG(}6WP-h>i&DHX^"
        "1TU?kd3M8Y5)B;QX0138h~ST2m%^@rzNkkrPJA3RquVW89TPoL8CUAp@7+5Ktew1=F96u+!J<jE1&1w%d-v#-VG=f?HZJKZS"
        "V6Ahkx(k(cAWOeTK-=16yyMTs3*tPFU`BO;f<B4@-W-$xiqqN!@JsWWsVCnu=ALHeCpda-rI-GI7Y2GdgW_kW>Ug4xWpO^w`"
        "%#r>p|Z<Ua&>@;p4})4{&t**QWi^=Q=Y!CiDq37FWef|PH2zVcw-dZY7WT@_fmPd_HXY&OM%X|4^(b;c1VMug;E+;%mzCTha"
        "XNIWtYQ<?mr@n_Tt!)OiK9v!(`&y`ptP=*0sbe;O@s!)k-RMaS&mDK@K3SyUq(h}SpITurI_L_Wbw`QF1WE3IDa%A1H^}|)="
        "w-pDxyrkpUTB@g`ayk(PYc1CVEt)vM#fz_i=bvM|zC=F1M00+LPAcm;o?R3;d-@^TD8T>o)vpi+bA0r{5spV4s>|m%3Sxu}9"
        "kK|^`6Yh!%b#PtSRiB9ik=b&rPZQJ47OA&A<-d-H88bQSE{&Y&tr<VGVPmBSWQW(q)J48R-sEGB8udYT|Iw^NAJ-&%Tcb4M>"
        "aH1lGc9IITCct)>K>0k^aV_Epj~D8d(z}XRlY+i<oP3)MsjuG)i)`L95~jI*LrCvQtYre}%vMPyZLvD8)4SQ=H5mU>Ww9w?t"
        "Psb~2;sxK-DJX`-;P<Te!0f6Z9VueqKh=X2XiLJxYJ^4k*eWe-rM*NFm`#Y$<&N5>B^nT*Au%O_JgF`}f9v|g52TwbACEwQR"
        "=eE+-O#gnrU9?k$Nb+m=at&B4kqyb+p*)q`dLFHt#MUdmwwuH@mugpOQfFV4RQ5J?G=uwG;5;H<dY9WaHj!Zcd(1_J1+Jc)<"
        "X-Wn!L}EM4vJ6Kj$B436vKq^hnt0r2+2ta|ybe(@9Xc<Cj6Ir;@SXS0@X7m7cOkX7W5DHjoWx14m<(<TA*&7BJNb?~uCRwLx"
        "8~uXyTNt4p1ZU7-8%W0v(4b-_GQ)=lifDP{a#EHLbiWG8y=XR;(I)8Z-J5Nwr|fx>$;P*HEE?d(wjeCGr@tbNvS(-RpxIta{"
        "!IU=Ee0)+1Fj<Tg(sop_xvatFqfW(zECHC6S*|a9dHNmDNI4UMq6{-n;4IZc6c;7K%oqtLSly3Cq?6p$_ioofBLHWphq_%F<"
        "jjTQane$x*X3Nf7$Jpab5R7E;%T%yk}km+hwUaIm+-w6<siU<VLuA<b%IR!#C@#@Rpmsj+l=iY_;`QY)$2w=vDwAsx-M_)A{"
        "Fr69<~VM>gV`!Hx>I!mI`O{FR-ws(KUs&P3;^rEb)lWCin=|cn<$0^dFM-`I@9jbGj2c@aeSP=PPt2drDGnm#}TZI5zSbFM<"
        "brQ%x+!sh2Iz=VIro@`+_z%v25p@eF=1nl5LH%-$_WTlY)1x~-M_SJ*IECcJudwVd@gg|E@;F2}zeE*J(XZFW=V59n32^f82"
        "(x^wjpwtU|I&n9i9&STw7C_T^adS7I%^WzbTSmYj_D{Ds-V_1l#5ZugO%pBt}Cx8owM<HtZc(Doi{W-@BI86`E-JOO#ZELa<"
        "p;9G4iBEQ8M+kMisLkrM00mQEd{c8DPgq;tcHYLuMUQu3;M>PeL3eF|J;GjxYY^zaVZaJo(|j!sx^Ap%yoYj;2+dTAh?t`3t"
        "h3v%w++E&RKi_P!0Pu)U+{k6gE7p7UmZB=SaaDW(Sb(_p<`;Ar{~v)KssC{RzuC-0r%?8J$vs&k&B6fxLX#CVlPxVq?7LHYg"
        "fjOZWX>XLmYYwK>1CMX;7^E#9q$1bZv1dG>9UrE6_(NVV(yY@o-DBVx@McD_KsA(04C}L9<P;!$FYuh5vh)A)~I}xcGolv+&"
        "nVV@o!PzLoY%;<0C?Y5<vE*fSgtg=}IxLqfIcg>QY}Pf7$0NM|^a-9m1dc*ran8;boRiE7Ss&S?>o7|rG~*0c>k?rUYc3NVE"
        "u<6X#MI+RG=#1Czx~@baEFw+P91`z1!OoKN>7P$jdN}@yH1`5Zr9EE&f;M*P*4LWSFLZ1HK)y^J8_4{=qopTX}EVh{D8Vv$m"
        "fQuqDy_*{nNGwlzQ{&KIf5W5%s9s9mMJFhU%}3BeCD$weD}ehOo({+wcQCPrx5pYRw5mc?m{=wL}Tc(NT{|Lg&uY-YLy>pYL"
        "TXEF13@Cnx6Wm4oj$b3FaM(!V!OvP*$_rFqvXLwaTsz-uJgVFj+1uhz>Qe0s2hy|u=`gW{_0Kk+>pU_M`Ay)bez74;eEvsIc"
        "RelOZ6RE@~>xi#<3b8D;Chia=+Ud}hgJbWX~Ay*yl9SAAhi<4qv!|DO(GzBSGNiU|6uq)Fotkl{zBG!B*;vQI^U+P(@EP;e!"
        "SJlneBwdB9D-icfgyki|@(OXgM9OMSicPXR5YwrrXGqf=J*70-02P;o#RWdfaunx3M$ug1F<U5|ju3`RbqI-OW2LqhWru>~I"
        "Brzzg^3=E^(9tU3#6H)Tvf@<LN4vb)U@JSSRlzF5$ua*C6tBfCN)7}pW}oQKe0&iOmk8~gAQ2~2dd7bB*Cp4nM3cNJ$r_e_J"
        "K8hCb^rARTSxcMgZpZQunka5kDbc38-Bg#Yozd+;kJywk8(Gs_EFAoemrD-LqrNzx)(`e|dqc)e1kH9%1tMBdjP<QWD*ph}R"
        ")kOzBD!W@3j3X_DPDd3=g;pVTj&A%g-|qKY%-YUO)t)@_h(iw_^1;X6+r;n8V;u09s=ahwMt<kLz1^3ye<Fu`aPV>*NSoj%N"
        "S)Q{fRnXMP}>T6Y=_I-(EK_`|ymD!IvM%5)!yH~Y2^*EWvYm8q^N1Ujx_BZjLe2XSSaLKDO4j3@X5|ni+zFQMULZ11KgsZ4k"
        "M=|B5S__TMCK;YQJj2t|3=?rH?IIH8irGr6?~yYY;(N~<<VlQRGD6gk@#ypnPtF3prn&?oLfzz%(osjEYoYY@@z`2)Eeq6Pg"
        "t7~;sA|mD6;>5_n>;68dY$DR<B(sT{)unZI1mQcn6OOMUE_Eda10Srf>{+c{am(+<2v>wm;R#PM=BBxaii^H#P|)#{)Tu#QS"
        "2SiE(f(WN8NrUpZ?rBIIcnPz<gZ7NaC8diEl?SK=x?+4w;I9*$eLuvl44lCf>+m_y*L>S;t#v&QtqoJ{xGQcdYzY5w@H+`k&"
        "lJSO&?cb9e$a#dkBnH{W!rOFNx3@n|$}w!(lM2wWtYj*ys}9BxAr<Q(z^?>L9d3Oc^IOY(Ko&IkMTnKnuChe(e#rmQNoEB1a"
        "BnkB-MJCgVxiBxW~F(mj>=(R;jc?U|;tk{mkG!d!o6(*_XzZ@n>TaYwuz3tS}r)zPPjD@(^#_Kt@RQtEa#a9*k-I+kG<ZOJO"
        "Utvof#wx~XQL!(i9<d5(N@Ju!gKqv3S+hV|K1Xo%1#s~xvg!)cxJH^y@!ltYhSSMo#G@J7<0;zXM~FW87;$-tsCa>A|L_-h^"
        "^;FgfBs8MivY)q8KN~e*#vDq#&X1VMBLP^LOhz0+#jH$qtI7aTwIFhq&1Dw;A){$xwLJGzD-2ZUsj#<J$7x~=-{3lpNjLvzt"
        "8d*i}`9(03hT`QXSjQ86L6sn--7cn?+eFhm7gyBukNua=S+4Bt_P=yl*0ORe&ZOgVb>ol8wQ7Lz4O1AV!kUkaet7q;qbPK(j"
        "1RKgO%o5?}u8pK<oRAK=l+BgD}}BzJy>?y3r;c6%*qPZ`wy-(>rNFMrp@OCFp<B`wRteT))HOtn%ojQ?uz!;hZe><DVL)x<!"
        "#w48e}w{}NUc82L2L@iVIOwCfN$ApBL=3QL8!f4F&aE7jpv0Sdvlxyk8jk04^`%-=(paUe$(^i=qdMgGPI2cCKKXxs|m3Byy"
        "IqOg#OiF3+y0cV6Jh4INlYm`i;z;S&|6<SG001BWNkl<ZhiAul{4m3NCqVZ?!wD4~Wv1m>C7nd-V8K-Pqsd69D;>Ytc!IN8f"
        "{bZ>rt-@cK}cB-3N3S95|yJcyNPy_xB1{?26lm5(?Lv9Ic!m6_nU|<0^`W}c1#<cLZ|a)TZ1{_X0~ri4%a<&8(oWLh$8vp4v"
        "gV?<mAGblIEPDaXbk5bs+3^QyMnFbfmWJhGl19NSHZEK4oZMYC9x{o7_zso}6xJJvm>@J5R3di2pKXz6x@8$kQ>rNodZl+iv"
        "W#J-1zs+Aw#&`<dqQvBxE=DXFQm(Ipe7%yGy#2%K8}2HhK62evj66NM_`PUYP<W>q8ejf|DQ63*4!+<$X({Y~F;^0wbkRX-}"
        "U+@fD5)*ql^WvIKSss>eyDp&3y`P*B_f3Iu%H}?)S(|WUQCDBw}bc;8%^RUtdH<-j)d7*ayx;+Kw-0s|u{r9md<D0mSJ4F=k"
        "k`0f)Ub~4y=|h~`j=v|idsDZ~zVCb7*^YkC&iJ_dt!OGk=VHv1g{Lt@36hwFI8t(U6^&exL#f>}Mak5c+W90zm3k+(YJ<agp"
        "<Fnj7D8J>HktJ7VVPQG84KCgy*2}W2aY2t_DfuvCvR1O_I@U;ZHX8PWm`(h!XyqrlF?a)KwfIAUXWdTg$KzRN9{TC;!9L7e}"
        ">}4FVL;8P>m8K;}d*!`4@=u2UrFnzM3y_QCt7XBv>IXUde%*Ru{<Q3aD!&Rfq>i4-thKUX~@!n+j!175x#~q(>izx;E=>jaT"
        "JT&f0{%cLn&dujDrU!t~Ip?C}4y_vXKrUFmh$I`f_1P_Jed*<_OxCAH+%(2`qjOO~zJP>k5Ijl{ns0Wvv3fB^Y5KoTH-MDjx"
        "r<i`L(5FjuD!-)|)jxE`($dXz;H-{pNHNAS%ozHwuu-3QFeYaj!kwq5S>^8g`)%UULzB`<=_qV^jzV)p&UFBF;jih(T%jriU"
        "CWAgM@9m*2R>-nKJR$0kG2tYVaW-3ku14h7$w6WB$KpMa2USU0dJJb+trqah2m{aD1bEObD;_otr4ZR#i87ldB#~{+08B0k8"
        "iXMRqai9vnNU!c^(z3UXNO28yVyx6gR;Q<@I&mpbPLJuO^n1jOwqJ<Xjjvp@Fcr;=h}}h@+wKOKb%RN3;GRNby0%WnnQX)gM"
        "LV4h*niSmyGfIMw_2Wkmom;^Z>5}7V?*7w<(k0N(YdTJjEas$B^<3(gzhH+~_{CF=1za4_TICwphuTCK-<rw*yo~Dbjo656z"
        "dAT4LnjsnSB-VdFe+y8B!Z?c6Vvlu3lOmcD4>HyA{oerC0uVj*EuVSj($oOhi4STFW5W|@)`pWlf(rxnrJ2615CnqEwF%$(C"
        "Fdjp)EF!^jS8N}#?v=wVmW;vpe`=<=GRZ--7+vg(E<nwBxCJmry!Q&1;BRhOpPA~ITg2?i=cKd|T*X=@{ZQVB9&l`lx@wADY"
        "b3AMR5Vwy$qDtcIdEFyliyU=cXQOs`?1qgWvk$P{?8%MH3X5GGeH*c|j*yGvBlhJd#<Tpo9)|*-4iB?=^r?IGg}>~A_4%2`H"
        "b8Z5c&3!Ei|slp45aswv!z%<ugqZ0X+V1JPPLul6{gtSDd<0qQ)g<xo0}`X$+mojJ9%v-k>}U%aR|!_vix+;=+q&Q+j*5*|0"
        "Rw~^L4`YB)>9XHL}0r$&4OzDvQ(0(W#1S-ffw0cN^X_hZgCDd%yA0>}K+LvSioIenXE!49rKbyVu=ZF!uoyhLjDJy1tlrI+0"
        "$Y8$4}r5xKIm`H(`EE(}f-?c?toLVIotW|QA3Q2X>8wFU7>69Xl*&SK}&k1heX<`Vl5&-wThFwB-{d;WLp;Nu_d^l0}`tML;"
        ")GOz^!lPQHncO_j3-)RSFVart{+W0_=l1}kymjgS{`g{$!sjJ+h6BO%)!6ioScCrs_l&J%jYJifPxKIPS0Pqb0<GAW?sFcq6"
        "Ug!_SYl%?w!U5`<-DDxiJd1h>;-Eq=U*j?!p}qG9h(7opu9Ry;O@Ony#POoVESuqA(qcXRK$>bpuJ@uux?G{Ia>)=}+3908t"
        "C0*Y;p){rp?Voz0g4j$jvk>H4{+ng4YZ>kj?;ybtl`cs3Tm0H*C?_|2*#lG(U1E|K3B`q94w+f-ak49k})b0wBt4Wg3=f{#w"
        ";^Y*s7}09}Q8GaqTC#{r){|g5%M?IB2~v5(+l%_i%c;(q>83|KsCh#JvQ+_-B3&@4bH;AKtl#mtVU9&+p;n<WQPtT+_>WieZ"
        "0*rYta>&Vf-aPLfcl09co6l;r-DA;Ml?U3>kwl}%O3GTy*L-J^Y7iL=wYSpU&KM;!!s{g=LuYgcaJbaAGJ3&s{AeMD-8J0lU"
        ")^E`ten7!5@8mhx;HOqv?#lx}6#;MZ68bL%^5};QX*g=4ocP`=9wM0mgHH?|YG`k)dyV(ap6^Hp8NM+{E5<90kon_3+l$(8@"
        "!nsU39KTVFBvwP{1IiNu<B3n_dUh7JDCrL<XPiW5fPUOVQPA-r(^Mz7iygTQrDNE{A+*>!gt<OddabEIPt+$yku#}a{A@5{M"
        "<^>sEN6Q(<Sy~nO+&C*`eegDmlSiTYz<V?0(H9<*O_aPmW6yT`lN<5ikGb%aP9I$e8i&2aX4jjOM`$fwy~YFjEu<`ueMo5@q"
        "2obj_Jpqw9Mk7!7?vUG%5N`hALo*ooTPhh=>9qMFo@4AaFuqcS8h;w4WdTos8VpzV#$mo~vI?bPO5%ilQ}`bdAwY*~J`@*=U"
        "?m<G4P{-1O<y@hvu!UiFi9HFo1106aehUmP3s%#97Ovo#+3JRdu{<i<VnLc2~9hI5`|IDHI{u~V*EUS-YTPCCx0lqV5s)NF|"
        "Mwkdq7(Gdx^<T9Q$blp0ui0<2eM9EF16i39ANUSu_2!^)^37@+p?1jc-yu+?+<B|$D&b83(8ac|OT{ZXl?GUzw26+(ggx5I;"
        "A|xR#u(+Le7FZstJliC%IwA94<xKC1W7ECj(-oP|@7H$st}e0Llt1c`$>EDhW;}k4p6gAwKin5Rl*OLkVH;iCc+N*B;{1{NJ"
        "uX?h_^5dBJlDY8#Akr9&m7P5d_%^FOu!{%X0>I_Npv953>Oi+<Hg$HfCnKSm-)LaXPRsS^_0kyPPl25OJs*XK>zqXjMj&k2s"
        "KKORXj+NAH`(sq0p4wfX2lhvbMycVPZr5wFo=(CLHZa*w%{&sMvYdR4CYGNaG+%L9AEs;{e0a2zeA>QRY}I7g&}RqNI;9Pmx"
        "lD)n_MTf{2}URfUWQVy!kI9rV<Z-cnRF5=tieKS|w8B7`FG_-a;p^zUuU2CF8O!~#ohhHjX|L~k?_qQyM!1_gNQ_i+FC6z$m"
        "*<GmeRx_JwOpohFZLY7uSA$k3lB#;#?YVy=5qAI>_fRN1uOiEfGg&)En48_CBmvfb(dvOmFv_j(U{pbfs;xTUKOeS~4_TV%h"
        "4P)%@PVmx=1MKfQ+Oxblt%Gqr1MYr!i0M2<wwhv978C+Qe`knmS1#lFK`3X3qy%<YE{&|ik=~#zT}i8wjSzl-ir&XnK;3YaG"
        "0BCK3j_)DjB~O>0tzKk<oOvIY?T`;FLF?e%VZl&X<h>4I%!y`c(LkAX4DR|Y(c)Qeuy|WaaYk|=%gb-aau2#Ft+X$5o5kOb<"
        "jMD^0H~5hlr?<@1yU!lXY-4_cApZ@ZeBW*N#=P$eJ|F#?BJDl=qbSY06BwcIYMT!B1TB<V?%Sk=9pr%KOYt%^TaU38hZ>1a_"
        "zTJ#!`Ex?@#|N&7Tq*Rt(7q9$lbvH>AS0lI2%?w*G^i}>67{5j>Nix<!PX#S*+SExR{5!Yupo`$A9E5~@Ay6q<!<b+u6zzM{"
        "gZoI4xVd{Q<d{CwN1xtNDrXdf{E%$jYLh)bZ$$2h;p?!W!#BjU2>{Ab|K9_VoaRnVgR<-&I|GJf!a=wzx%LWQ|v(eJ3I}OVB"
        "mExO@t03E~#th*}BIdv8B*{g#C1A{V+Z+hgLHiLI?Q@K$i4H&ac(J$smttJ(Q-1DYyocw0`e!{v%6C(@3dqGFA-hWv%|RrfL"
        "_%#SnW@Vf0wUWjmF8lpo0lZadnIDOMw~AZFCQVCK0to=K9XfBzH1&@DYXneB%I{z&@2mtp>fXYsz#Z!o0MIi+)!g3XoSVn7@"
        "g<^uQpKuS{Nlg*&yXdQ+414`(u=Gh~;{T)qE)*&z;c@imX9PPfDNY9Xlu~!H}xlM41cnhp55Eq=May<d5+WV~x5u*<DAvhEr"
        "Z=;zR^Pg4-mGhdtztuRqkBT2)KAC&avNae_P=qUr4kA<5eYt3`?Ca1PJUFc@FP@$5d@Ho_o@G0Rh|{T7!-eaqIzeXQ0gLVt)"
        "iUV95)`RXs@+Do^jwqE2ZCUJn<w{PPQ{^UFO=AV8a4<Aj@@2&CrwU_Wazy0ShqY!&&$kml-ii5!#XKjVoa1W2leV|RTADzn5"
        ">b8Fip?6i+mK3!GEwjoLeiC9l4wZn>Kaxlp%ia8Vlwn~BovsJD^F@>ryo5&^^aha-Fed!O4%S5@IT3M>XbD!*ADNa%F+z&KQ"
        "bFG3wY*P7nQ!91`IK5|-@pwIX;EvQQ2m}L786^p$B1$$OokeEPO_2BHIIlx$b0D=GRjs-J(*aXhnx$v7o$T3bHsw(5w0vRR7"
        "r~Y4Jsv{9+Jse@m(%KdR^wzCCb{|5*p4+aqigtX}**yK|3IcntirM8#O@OXnI_Ws|C#0xm`OZKl(eOWifh#3B0I*&uQWsYPc"
        "^_N`wv<Y*gWYD<OMgn7r2W9N0eT_`(yiZKUjr7~+4aQR@6uL1>bvJ&}0jQT(`V(X)gMe-cN>f9V<$x@1gzgPI&N8y6F>&-*)"
        "e5+x*FQhi0Aq5CXukLA4y$tR%hleC{m#<dPtk$S1lE?$Pg{!~XN|AqQB4HIog7~Z^|EAR5OX+grYf23chR`yT$sL%N+QPF=j"
        "9KvN}_ls15=lkz3c5p*wLdN;SWQ?VERSh<#$JDDbDGVMw)Kt`M4o;ebhmlGeiahBT2+JJ);t1ZucY%}J7%tZsvgFerKxcM#d"
        "V5r%CuyNVZ#dTG$VP^AwZeKqTP9jUSu?|Ixxir1Gp#UcFa@6I3lyWxsPV<_y0XIRbc#AnQT9T0DN<BA@~D8%wPgf(-Y4pQ$-"
        "Za3!Yn6}u|i8Sw@BF)2C*4{vl)VxR-_ta?ocKUE;XshbE3<F?<1xB0@o0cw&4UrXXNY?ZHp4o+_PeV<E+7&U{08zE`1EWKK3"
        "tNMOt`h#|L=j)=j+n>Z`g2ET`@5?MXxJ%C#FfJ(~(?d-=6D@bXuG8P{*Tq(rD#&T)MZ;o$1a7+!iAdpCaucaEkQT)Kf*U;Z+"
        "cLd=qhR#{YcIQb)daD0sGFaK5ie?Ry?v3L2mur5~k&e{Kg9(M4hm;WYK$t?*HGcXY~n<RZ?EJYS2=EpV4w!wg2#^g9r?!-3-"
        "n5<-cBg$uqkib)lp%uzQge$J|7K`N?t8{I#+XDu!%b(~D<C*MvR0T1?)-EZQjS&g^Y)~WWMSoOsn7j}fofXPjaxW}dCgNU(;"
        "ti57$;3&5;$0#{QauwKCjO+Akh95-U(sO5>!NL!AzV_nS3`s~GmxvsL0J->NrGNv9<Xehk@lDgv9g}(CyC}V!IGMD&<UVR*2"
        "L}0Q9uFT8dXidS8_vLGl59eJ~ASTRi#9Wwn|;YP7o$Sa-$KYGHmnVXUMV!V98&l%;Lx1wDpB2WE@?_{z=9LDf=Y9^pqj}50Q"
        "*)<EJ8YMPg`0^=&gauw=!ugl+9Ep)W7^{y)yqC0*iT33~DnIenFj;}a!hPbsx-P7hC%w9W@l8EhXn{#IA&<msmqyfrU7p8nZ"
        "LA;ilO(73oo2wpKb*<#msVU*%Ml-3M?&z*3%7@Z-ndA6DXea8XgeY8%ePw;4}L{2*8(~X~|`SW=VHRf~((kFS;g1k`n{V@(D"
        "DAcNQNf;+GlPbn0lD<iJ*8Fm`44dba(4ZPxS7srRpPOib7#ZU74DtK}j88tm;N$`Jkf9&>Xo3U_YJIVc<F^>ItVxsNFgEL)n"
        "q|LMMDZ{p+SW=4mFP-uGD0-!qw*VdATFu`C(8xa>lJS9Ttngo((*c+E>Xn+`a3(iig}jd=y;(PHENo*VJqD)qGHQ*jdg7nHO"
        "Mm21egdh853{QZE}jKDtmE5G!`;9S)yaoeG6lC!L3(oM7_Q?$~>)1<TK4wp1t+j8~FL1t9W>Nis?GVe6_-H=Hv8m0nd+caQ$"
        "Wc#lQ8p@z?&^UlqweEh=$;4iAs8dvIABaqEYA&2>@XgH;VLiZPj7#l86vE?s{GzxMK5c<ayCDB1vCPkeJJzArOiH)uuhp9Y6"
        "m;UV_pDZbs@!Ifx+9@aQ*et@BWfI*m}m-BAcn586+uTb}5T<t-cacK+eN7hD_r=`kr<h4-@mCYtz7%Kr1ABwA@ZgDbOs<V}G"
        "MxLt~OS~-Q#VQ^5)f8ZMU6#0*w2?8WJoI~J65m8TfLlVQG9;VT*nQ}cCtYKe7b^b^yuOtWRVgy2GRv1f?T{p;Y0_A96YzstM"
        "&&F-OZ!*aekSF>%9Hs|6X;NxLsnai<#xd4!GK9|E7g1gAlsg%L}Qgq%9!3HK8)sN*{)ceKJO=A%e=1j$58}?60)M=$7ob`G("
        "Ay55E6A}6A+O&^1{`T>$)fH1uSuM`^1lPyjVi^f*hLds^9j{AEoQ@_;^8dLYcU!?Q=6$yD;^}YO~o;`C0sq^Dc{@w$YU<y9B"
        "Fi!`9?)TJ+-B;PI_m_9sflHr;{GJGvCw+WyS|MoYl>M=tjj&qlHarC@k+X4IYyJK@plgHMfV>q5dmPu_&>!%!Qf-7@3&btT2"
        "Fc<TCM3>_8gteZ!l@KG@M3)0Abn#T*Se@m#&6Y)>{-_OCh{5*$5TvZCUjy)9wRRX84AcaGnq>pBvqeFBVxKJ^wi?g$hWv2?g"
        "W{FXLh~DxccCr(Un-!vLiLmEm5jB{n)KAJWiee-Y=YETPwbX`5ay$k@@ppKTT$ef4MGh|t5e;HA<Wv!DAU7$AQ6wy-4ixhet"
        "{r|}R>6n~q-Ny2IGrJ#uH?Db)27CbRu60XC6c2P+u9|$o!^yZFOu!q`Nvb0ybXy0k!0Oa^pvGiL)aK!`7>kCIxBEIn_*a!%+"
        "2meV7#}FD2y<U2KaaWqyGe7dh=&6Tj%PQ^pZs6_LJEhSFT>d@yS}~%yHV_`0P|0>6L5yxcb`5c=z6!oFIu}5@2IONi>KaqYE"
        "amB`{sAvCfy6X9eQn4tC>_#8MwlE9{O7#LYjKAMsgr2XjpE;rtJfc{422Z|k)h+WR2I5AOdy_6Bcbr+*!z{+Cg%{}{`r!lX$"
        "tZm#0P@=fgGJ1E0jIK~wvSxm;v5Syh&8mOCO1G!&JVENgM+~r%+!iX95RT55m5ki`4Z}T1;-^tE3R$0(*Q^=O3O(B<7@hKdu"
        "Z^^_LsqVe@2S)*6X^>s3CTU@OHsw|{wpS->C_ONr)pI6d1<Tgd9W&q}V0nA1X-Q21bfBOZZCPtRPM1@mw=^VIQmINvg|g0#L"
        "l*ZQ({N*g*6mOHZWN5Q&d{!kMIN1%LezxkntD7h7COsoNDaKjiXFs-H31L}RJLiL467{sj4E%szK9<ewdBPTvJKhx#S){7G?"
        "1sEUeBMTJ^$eQG9alX-6deGZ_|oGu&FvW%q4Q8%<Hf+`>k{2>?d_x^iu04uF40z(oD!)$#Pp0NZ<1r9&_8{;=Q|ASARA?$cU"
        "7>*WD)N9=mQw4v~X-QleL2RU@cNH6z5m2z~mJk%+roBFouB%`P7z5KhQa_vf6>zbRdcOmAtJ*=0Rnfo!YYz;y+>?wgAoxaS-"
        ";r(YD~{bI+9m2E#-RPkd+r{3~~4by3|U`;s(lS44%*CsRhE1Ks-cQtFe)=p~#pcn#!e!odE$)_039w46H!EpHyqlyv-1%ft)"
        "M`xyj8zh_NSe~cULxXIYi4PMp@v424Dzuolr>tjsJ&~E$ZG}aVA_`-nHvV{ssOO=amME8Nq$O=>0)!M&UFInA5@Er0$4XTzb"
        "jhc%E!PtdNMWQ7Hu{Eg6J{6Qa5BJTXQU*IsRQ{&iYfdpt`Rzi2stsaP+kk7bSyQ|M{(qhF&Ygp+P#Ed`Py&b^7WUnC>y-?<u"
        "|ZcXLxXQf^aZI<F848Q*!eD{S%4MCbEh1G2A~;sqSR$WH`oqn9r9=I)Y??!Ole8e(Y+SSGC@Y31;e-$f7=dtT4-gRSwMPGqi"
        "ey+2a4kvN}Q=(d50spWgX<sKN@jAN@WW>R2XyB@uu4&Og9-7~>aT`UZaf<^=!X-M@>>&qNTvIrvrVOs?R)yZ<k)Uj6e}w>NZ"
        "v><-9`(=ukS$e*I5hAA1aG$_Xdw-2$yfE+xQ8(CvxSy~lFmIIk|b&f5}inNchw8<_>{<}3`bedTFJ?7MXkAkYKL$Xnzmb3<g"
        "vSK&?j!OHXXowQtmAbu6Ypj{MO1^=gpWHSIyEx4+l_p)(bY1nl?QCSA5<dl6m*mYcW{af8lB3NJmge~w1dcPz&!eQNw4{lLa"
        "*EDwxy{)A)zMMxQJtyo@2#B5Zp{K|nyaKOesW-r6V?!5-K18ge|r7GG6SO@eAbED3nyeRGR`;1$C)_W8}jEpIAMfRveSi%!k"
        "Wj{naGLD2_gvir?j@TP1NruSeKOP^ze-FJjvLn8A{l;1QyBL+P?dCnXM2=<^;=-9&I>CVwG-GfJ?hOxO#PjOMAfm`z?;!3R4"
        "n?Jq8qdhcfo_w8u@7P_^sc*<_Df?xQSc5Yuq?_me*UD-PL<j7|>br#C5;(zo=OjKFVYN|UkS-%|pC{1+i<n`50b;bDiF-yo`"
        "U42v};t1}FykATyA@RuiA2XWYkANh!z1W^-dEl6L<=Lx<<r3BFK0SWQ*)dB^(DCHvJVYs)0WHLayUSd&ZLcuCjSX2%A@X=2O"
        "SWJ(xP7CzLLzzkEB}-QkcK0W^m$H;aA4n?Pb5nF~1LQiXR22%b=IAF01}r;L>yT9k$?8yS!SOYf&e_qHJThiRm&QYxWY5peP"
        "^4>2+Y^hqZH38rh@|oG-S7M<-u~bY_O4vVn?L`HI9V*Q%9ldXiY!AIN0?4my575cdulvb7lrJB=!?kBU)R5`F<nttj3|(CP)"
        "|zgoRRw%AsojlrLyzzmOsTC`vrn#irX}7C(_;+{lN<h<ZTSF4A^F<svZVyh&ouSDWVP5$eWoqdfA7QlpkhzeSd~;9_H}83?)"
        "j`4VCUqmu%VeB+1aEGpuU*oRXr!&zKl@%PkRxFw$x=X?K~osd!(mRIKYtkby~WU8A4$&K35zx|LP(<Nr}9o}H43i6z&0ft)f"
        "!;^wlylgOr(F4Y`WwpgdBC3>NWoKo<WC~ZTzA^NKl0pmTaj3m$R!jdOX%8boy%vjeA)=h(GIMMxPM=Vh@CF|0avqKIWUbu#A"
        "@XOOTmF3=C+MsMyk&dKGz*zbhmB?|-`u(B3rrgK*5u6umG(<n?OEQOCanW2H|E>cjxc|Ff`?2l+ADfVEyqumf<fFKyw%k3xB"
        "NJ|qCpz~W@o>8hcauOk2+}!rIqM5&|07)?vn=`8&)3c5EySn$yo4~*CA%=}T@3o<PtF%oZ(*7C#b!9|--h3Qp~Jr4M}LTCbx"
        "iWaKy4j*`*ljeU5T@UxS#dA-LQXuyyVHTaYfkb+;mGy%H-rHNUfZ0%slvrC%|@NDlan}wDJUGOF!H4hy570Ub>0BF_SEHlVh"
        "LFNV^_(2A6R*9piK{Q>lR`__QoBUy(z@c53SVP;s4R$mFwdzcfX327%3da9v^B<=u<(Yx{ceX9{78d$x6&y4VD=J@+)1)JDz"
        "#z<~U*OYkRpnB&8C$>4mAUi{wOe_L6CT0tz;eKZHG+uXa(+U_;fzOH)07k7EgM#s9X)J-V@zluvH(1{Rb5F%q2r49&08TcDS"
        "ib^zPF8!`aTw<?UVK6;J|Lg(cVgavRBdrQG4Gg^jV))pNhKPm(1Q9t_Yb1jNqlO0ECCY*p=hSDSP-uZB2+$i1Fh1DDJX_<3c"
        "W&eAt(&-g??XMN%LR7E+ze~nJ2}yYe`~TMhi0#85&IF!w8Y-dJ|3N(VKrYM2r9(Ao-TNmQu>n(1f&lX(hj?P`7$nD+DDzOuv"
        "#oBa;43D(4$<9uToK#XOc1K^%HYL2z?ohPv|?yWHMW$t_uA9zx%%-=>G%pe;ypq5DiE8)vtd;O7HuZufPvm<kKT0{T{OAQk*"
        "9uc8k+T$cd~(ee}mWn5Qe`&Mt?1Ly4cV1Unca497^uF{bNCB=p%dMVgi3tM2&!0w-tRLL0EWy25m^!kxPhrQ>z;>ICn-e~7D"
        "BCaBsR$FoDc@zOrte(w~ozj=U%`44gW-a|BDfzzWo)>V#d{%w8F_fBr(-q{(v`X3{xQ%mUm7_YzfZ{v@?cZhes`M=^f{;mI3"
        "odgVJwD^&<N_UuaF-n?N<RUgDO2(3PhSi!rk+vSXnpIZNpgX}Z>6xUSNnk2jw%pAQz3kHTiP#N#O85tHAoPr{L*1}EW2xE7h"
        "?^!j##46Ka;`JM$};OvWK1RREQ|zp$d<LWhAi>Dm@x8lAi&AVY(ptIN09BqDS;#$#~AL)nM7`txUmU~4F@dqs>J&APJQhMOz"
        "51RAa_g2iBWu6s#6C=001BWNkl<Z*TNib4D34Z_~#y>oN#m9ACEJi6+Uxue|_QIpo3hWg~V*5GEZzw^kD1k7@VDe>e#v%kE?"
        "w=vEfPT$DZ>%=j*3!m}<pVxv49xS#n`HneOt(M*GjB_4ShsvvK<P&-t{$v#Kp@*L~t9eRnTEE*X=ykk)~1%9d@|LuVNksbh#"
        "Y)S0^Kq}6e}>@-!=WtlcNG-YO^0aGXO`l#?+;_|4E8&?l->k18p0ov|KORxlnfvOCMydIJ`5LuJum1U;hEp^K@3Or2iSURz!"
        "TVlB6&_xV<_Mx{Ei*8<<9gOoTbV=9tqj;bEcjv;uD5~=%A3J*<wLH0YZ1+5Bm~EHAe_F?O^0|F5ySVPVu^lILs?`PToH(9*)"
        "Y>HS$r1vmI?bxt_+imf8}S!8y7u>gRyU6KXxkW1?g0vqU5l+aj@GGGA!?~gULg)BIp86jo}hjBKKzIGP(HYa?BqivNsGzeE-"
        "H^cd?nI(i8{~GANQ1q&WjB5s=}rCGV(UVV!gz=Op(_WD#~Jvd+6^?By74Oiq?y9I6p(~0}oD5gapm=Ql-3bcL!}wpT86lt(%"
        "zaN@tOPgeOl(lB`V>%c0F>F64{{ITE!AN$B2ot{{x(^87V2`6dY`8C={@-cy#Ia&<{hMm?2$sVRmcMU#=&6CmjgaWITgdKJF"
        "^hyNVk{HOm2hbL1^*$GE;c2+fr<V3N!KtUMe%8i%swXc5zzx1`QshmqvS|}2_srE7nZK&~<ukqe{D~$IKkR*M0X^yz6@Uz1R"
        "d2x(~?GF*wOteE(Wr%eaV!bMGdDp}2Y>mCWU98Fw^Hqqn4zOAWsEZaUmPpy5*ShAgGC~$*IIBLus$F53r||0sh{<VUJV1=EB"
        "ovul;lcV5dV?O;H4m!id@fsO7Nf{-;&tUBVEI+mwk{EKkKKP0Z7P}^c~K*YjAN_&rBZZ*h^?d+tdyLvvcQ5VJ1^-;DTK3&?L"
        "xYYX2J#z9y$)E3w4ZgzO%wauu;6og4dW75(<;^ds>N+$(Z<AdVl8T<{zs)Lx<aQR~i$Ib`5u;mRR!x-&ZorazHRIO%q1ro?)"
        "qyD{?v0FDt-qk51FnXh)ClpciR4A2mMf{r`m%GO5|Jmg}^wLe{w5#;(P;QEqpnJGD_e|1zhAA~u$*cMA$tqF}lq-CR%^s+(-"
        "?0`lKDF+Of=Zxq{sK|OU&oXsYkX<!)l$ZqnJuYNK8`(if)wG}_*Q$EiShpcOl*+Motl+2WbKmPkM#CBJTn+~t#`EB7QYqshl"
        "TW(Rt2)Fwr$H+g5-D74aLM@}9YT%XJv|3!-o8Z<#jGY)DQeUkNO<QF?N_sI<ahiMkFjAXyRvDp~;EMzm=~q}%e6beczh=mxN"
        "jyJJ)U)olt<7W`DeJy}H;20C*#V+EHn>E>k+~(q=+w769)*O5CFV%Z5I>vE?@xK_eqsibTQ*yC^M@$20^F8V%+t!>*6C^|W`"
        "#=~!k&EW{9lEjij!mqu<o9Hgg^C<Wthk-OO`~*ObAw+1TC99Zc?7v_pmdKiBY{q+!PplRBq1^6&b4I_fbB07saD{@Qx0V&rj"
        "g(j}eUq($~uK3hUJhZBZc@Bx)F2r?vFL!tuab`lXVdAPIU%k^u39Xj+22$gs+C@t+RQP7n_UnA6xhh;ZlV5r%ny@$LlqY>Ct"
        "P62qW}VLXtEei)JCL?kj+BF4mrk0vxqpIka)7;lNg^u~yX7-}zcnKCr&>Z7s+d7$ccBch^oPX{{6Ed+f}G78i_<MY^iIt&_2"
        "&mLhonn*KkkuFi59;2B}(IfN{$0*lpC0bq;>u@(u3l!5647pjaW;k0=!oX>05zV3814USg(0VaOyEpMGzy9YixpD=;I>V?J;"
        "EnOy_|}8Fn6C=-xb;^)&Q2>V*5<RgvlrvFH+GPgE6h{!>q0y_TjA!lAubI=Eao-NPFL95H5ZrVGDMcONFoL<0uEGz53tT7oU"
        "KxvEKkwPe;<brmzdToWVio5f@{BxG?{2UDfVc+5KWfEyHyw{W5RC4jdaYDTLC*XSrs7pooG>#uz|x4$&?ZD@?7O%avmv49EX"
        "t|QpJzuJ>_2Qln8Xdt>s=r9v0<HmXxb-DzQ`~;K75)f7zDm-lSJE(LF=PtZ`2Ji%N<f`eCw3mQ;=vg~SHI5^KC-GG<a2dQ|5"
        "oK@`*FGrG5Re{PXcK9YBCq!>k#CqnRJJNy$+*yp?dzfeNfWuc~NWgD?tX1Byhw}0L)J9G&TgH@L#X(Q+K@_nmcUm(@VCdX}_"
        "wjnaZ{%G*<A~M!}R*AsL28lgU9ZB1LtZl^SBgS*&f}i_%+Gh8>gWpr+erKq>jg)ms*+-3wCkft@O%s{2W$F-7q|YVUQc32;J"
        "|}bgJRy6vkhIaTkKN%AgD8{^QCnn)+ZNaMM;OOIu>#ifm69oP0jj(~!6RbH4jP-voF6eaza+*mNksajhu(^Tn#maT<=An>z("
        "SpzlBX<FZ)Qt1yKNXOW7Q%VphA}bu=~bNrPQ@y*;OjoPWOhwgVr%fV_hbMZf?3#mBYy`F=c#nnJK$`KGBivCurFEKM!cU=iU"
        "11);c8+IJ(64aU?yItcg5rbufAgLgqAasP=B%VjYFR5T_p}-}K2rVy_XQ4L3MvJDVz0SI%t^`t;H(F+z@hIY*q$5akOrt5bw"
        "0_Yh1EQO}Rym6=L!0X3MoX?mVGS_Q3;2xO4%Qnn)aQwaXibY{_uVwh}z=|>1zb{h7Die0+2gL*MVxm+MF2N;Yeh~Y`*U|lW6"
        "pQ-~Nt89&8xj>!Jz`D@Jzq@xyU5zZa%J`fW36^CkPRr(}f_zQ;-m<G<Vo20XXIrAsMmlFDLP%#vG-o2=s3b9E9`tncpCl?~U"
        "7a)z_b^F9B-$e=RRN4|9N>+YuPGszr76Dky|*QE(Pja9Ne^-4BVA4LgMaZ&-2VQz5%&j1))vo+BH5MZ9Dkom_^-YG6})+A2m"
        "Sdq>6MLMzJwn}{{rtm`W6;hh1?@o3%GlKiP^Hm^&1HeuJm!~$_T&r2X}CMMow5C4<1bMmw)S3TpIcK;rnZR@B4@Nxi|Nbgf("
        "VoIaX<dQL+QC4b{;~w0BiCxP51aAH4k`{^|06K<FnZ!Uq52|NP(MZ~yy0gJQRD>&5rYjGW|m>6BTOq3dLQrk}GG9yyMbdZ;D"
        "4!TU`iSH)@`ge8HIYcFFmHt3o7DxYI9%MMQRXJs;58J{rEO~=k3PHcWuoFkSzibGb@DZzY3l_xqW4}KOlUa1I0G_0}vZcjQ7"
        "g_}kxM;T)N&5y)K*&KFrhOf~r%nN19Z8@z?<*_T|bm|GN1NUhzKp!_gkNy9J5;BfX{B0YS?n+<VL!22$H0&0mYQ!S?opVr#9"
        "FSMjkv}(x+Ec2w8&vB##`b2>>9H^oQw`c7W7}w0mkVy-+6$TS=W#PW&5*Ukr-WI!ka@yvJ0`nxomb-Y937SyhkmC+Kt<N4mX"
        "4VOoA;-~(wt&6J12Ky4@nqcI2_<$Zx;u9z-ZuFsjH#7%Z8+_)YJu{ax&2G^;D`Q1kS{aUSJhZdwg$-lKY<2qS>i0u|Gs~D?>"
        "%Ka-9sR0Ntp(LoFN%0~!KjqLmEZJP-(><*D5%OpEkMw2cT`YqEiD7|S+>Pf|ybu=vhvgF%n2+=h$^SJ0$)D3Zvimhk<w4y|>"
        "EhIFxDd!37zOa#NB;$5QOtt)oNo|h^NZ89{;9_5G;P<)a}Gj;QLU!0e$D^q-Ng9#ZswVbep>*%uJ@3tA1${Q-!7uX4M>@`ay"
        "*%6vYcTk-?K)+a`Uu9_XDb^(NR|WPaJLpj%pAuhHD&A5_bj|m$VyTdcP)1IC4@>#>SUH@Xa>oDh&?LTe!_H>MNSg+WbS=Z?`"
        ";U&Ke!ogHS@3W{t@D*EgQB`ZuPm`xtkD(?ys$_33ONb#>_TTpoRTJraT*V>sEkCdF3PP$%WQT`eO(EcJD3>v?;IU9??%(CBI"
        "l^r8<^^UmSa{NV=~#5H)fu#P}2#Zmmmpy@TxWH`5E54byX$I*?cK31I1)zI?c64^YPp?3WZ8Z)~G~4ODK9Z77c#*d;b?MqtN"
        "@_fA|2u{A*vuum1-V<UXrDB&z$!NZ3b-D4=DPQ7mWx-?ZjN5PBtgaVW#`UKOKkMksNLsu`f?(NmP&f(e>7QHOZbQazut6a4N"
        "WB5#6xxPsS|Dvzd7gZ=&zh*tP;UZV>72-yHY6jr4olZW6{WDNYM8U{<$qF+dVizeiJR~AM>aff@o3EHx77D*oJ!pE9T5Ja|A"
        "^`aoKRRZLbDLxy~{hs1xm3!i;33YT_T0K`<kW|HYDTYIDOr*onWS-Nbqbt{T@ufrGyPUwa$b3u~aEaj-e$yp=l5)OKtauXUd"
        "HnT1ul@gp6S58b>lD<5xNMQ5w-cc*P<O$Y+Y<F?x(!c3o13dg9Umr3+^&q@WCpCR)ak~@7t`EibR^=7$)jzH1_d*d-%diF#e"
        "w-r8xmK1frLyg(5{WROT<1&GS(rLd>sW|SH2RpN_h#pz&P6(z>GY}_o2;4(gHtw>nf<n-HRg(22`GA&@oCGlQC8G==WBck#s"
        "b%k__K2D0q?%u%e1LJuP`+6KBOZY+e&<rz9c}QB7Q$i_S>gkv7RUQ-NhG8{g33+7|P9YRRNSVwt4%WhPB;IS*}bB<P+AULlG"
        "Q9Ud4Yxg|INoh3@;Y}^!>TiWSU_8(g%<DbT1Nw{lLaH5kc2f29Aaqzm)%{7}Wo=MC&ULlbaLn_Z7yY6yAkt&SSVu+QquCYh+"
        "?&E^-=QJcdNpd?82eW4((b|S}4|5yioa{FR2Gs)n^%26;yJ#N0hv@h|_Lywa*m`w>`SL`F|Nd}<s7K$)3ajZ-8wceqxDhWZL"
        "wB0IMbhtM?U#rq1B`b@=#BeGh68v>AWzFxp5fl%LwPt-z?EKzr?aU!1HcmkCT*@}4S&>E*BNrpBrf1fi;Nq-w6dh;&P|$)D3"
        "#RxJ2aG=J9V+B1=h(fSTr!9WyJ^wP4FIe8)?;gNHYpJ+xv-#PkG#CjpdxewM(ID{eE8vIulN>CeO=5)C&<^xrCyPkOU!)!w|"
        "F88q38(#Bx9GtJE3M#}MvwQ7qbVRm+AYyd0C=2vKo_x(X2$Q#AQ0j%NYx+*`q`BkW%q;oUn^EY>-`{G}`S(ybmI$+pQymXhR"
        "N;$YXuFZ|r=c>CQ$tkP4IWvnvhyLV3T<(qvS@aCs$eDL8KFJ0e5FZMB=mH6QYM|l7J6BK!50@g}w$w$lZcmMbQ4x^}#o7dii"
        "|4aX&IDbU+wFbn4HLkU|v>k7ED~ssDnVv^<kcQ!|lEuN8Xk080UQJYtju8aRY>zcPw9pc7=kKWI0hg2+LKT<>B<F_`YnN!zH"
        "`1f(f7cvm?g3oGO6nLdRsLib@kgg1c8s+$ZHKz^ahvv}!o*Y9ALq%}lkvf>RYy7L%9mgK_)HQqalqUz)+J=yrOWO@cA2fkVw"
        "YUGi))M0Eo0Y#rss*XU}YX7u)E)VP7NZPTy`@%WNedRb7SSk>BxktvUPSl&j|9LS7!W04V9Ff{Kdryuj~GtNSTUtPIHLAqn|"
        "s(TiuhEWXCKe4u=>G66{65mkxkl%@enE^Hdp-l6O*@y0_2Lp>Dca9C2PTPy{Sp(Ug{(b7u0gQu8Ojr6|=xU$7je(;#g<5@+4"
        "v{EHnAlpB(GqwbHZN^X)0TF|JgNJ4{M@@m>ZSsTcVnPrIDr$!nTHaK(WKA;JWh8VjH1W0nTeVRUP{Cis1d_k$iXF4vHDml93"
        "p5-B-2#(4i;bn?BGGS9!6TR^|7Oqoa+<MeCXQ{bEHXD}MO>2&GEb8XR7cv?&K9$5cS8W5+M(E1dyxrXD=ug>aS!i{F`sf1$k"
        "KV)R>;Z<^3`xQE{Uuh*nfx$=;Rsca<;u`D8X{F}&8KO(&%}m;s^m2VNRVK6{{X>m55w^QA<LD$L@F;01yGv`S6{k;dykIPeM"
        "va#<uAR0qvI*!ULVnLh{M?oUO&e8$^pVzhUMbS5axcO4(zs<*g=A&D3wl$6orV`<>tEeSSlQiMoOGIt*0(divz`^Tl6Ph9s9"
        "!{x#q<<6Iq-FYIgAPLmHTu=!vu*%8`R;4mW-#qpKoEMBTMGk@NwPqe*XoIEc{?3&iyAq(ONYqAvJ(X?h*HLzN+UOfreB=fw*"
        "5?|xSTq%4Pj@WVgB)#E>lY(WM01`{+`uL~4SgFzpd41ovJ9G*|^lgW4Vg9z6ThWOL();L;(NIVkZeJn`o7aPt<?aO5*n>e2B"
        "M59<!Lc*A+QAK5Xmi;X0`qACDkyRDGmW=TVA!64NsDoTbRcDvBV$I`|UtBDgpr{(93+><w7st2`)qz-Mh^a#+TO)U<=3$3km"
        "fRoZIZA}K7NSa1dP#r~b8Bn#TPC~arK+j#s6;Zq@#)H7oI%}h#}VzC6V#n=3uf~LI?{^?dOO0gDrl@O@TAT4Ph{FsmyMR=6Z"
        "yd7k=3ZG7vrtVH{AZeJ-TOJM9Mzz{r}0k`Pip={Nrr?(>y?Q!7>rD1&tU<mlKA?-q82}LZz5_w}Chj;_HZ{=!ER3&?gA9BYY"
        "ddpU4^Wciw0QH5o`-;n{scJ4M@jUx>!indv^3C(8zrP#M(S?N`gN;~fc3cQ4Y-fvvLk){X!CN5=;c17%~(Z9EN~h_)s#pWE-"
        "5iScH)cf0=cP9)w7Hf8A4!IF>&p4=p@ycfvYWqX)lp{+ia=T!LJB(jl9%0fcw%9@!77ie91aU4guJc)7T3UDw0nlthmpiP=5"
        "aH@B6Ckkkk8~L(8kv<%kGf!Ss4Zkkc$~{ODL$jpPAE`{Kir_j!Ri`LqP-~ywgcFUVYA38fk`)bwH~G37VMUWa;Wg#^?u|$1<"
        "u;Y*jTFp3Z5t>^DaiVs0vj_!C8VxQ#|@;j;pq63Wf__|a7{&Z3WNqvfcG}dt#tR~IKR8+oCsSB@>O*Itbn%l`+6mHciM9)Vj"
        "8z3^)kG&bjp?H9z~kne(&>Hu(|yVvhvw8;ZP&w@&fRB8?v2JCyFtE8v{F}#6vNg6PA4_qhP_(ExD&W3W2kTPLmb+j;c(^`$z"
        "x03m52#&L<bIo)jsz)%H{#8tsrSY;+d~x234NEYeHzP|FzF&<9>uqF)oQ#HdUW%umoB-h+31AN_KMy{N_f(J7|$DHctEU}uQ"
        "l-VUlbLfW>nGzwXF_qg#IwSpyERt_we^>OX`H7wdSPL8LTuBPzf5R*$g=uHMldVLHgJNVXjzlTLuVzx^0)nEN}96dS{l6(Jy"
        "dlaq^i9ha7kWW{5G(E+jjo|eoEN4sX_pfPVHTe+_Wy!V7OpFdEEXA?x)x%)eLqDdxg%bl+M=23uhl~?V7H8MpXZPPstmI25J"
        "0-3q_6>yC+uH}Qr}tt4P!*&r1n{Ds4v^eSyvE0HvWt0sg1lU6P6<5?eAzznFu((+3<X&7)}hNvX8bISd*jJays~Sr-o(H6U;"
        "f89KAGWRa9hdQvTU(hmw5Rm)!~O2CpEJ5T>H~>!E!P!kSg4}U*M1a<O5yTW!^*Dng)LD6}TOSSgmTT*R}4+d=B`#EYF%`3KK"
        "UuzSShFHwdEuqn#d>vkYxX1o08F_x}lI6>xC#D?oAyZI_H_+jYkEu1m4o5BYDLzSIh{raOz#Dj||r%Lb=1L&Am)mb<x@nhI5"
        "6I$%OFDQ2vF*OBO%%uz0gpO>%ABr&h#q+-+=i{n;_V#(Nb-@EEUSJv*T4Yr4zuPPDvw|Hb1d0hlgy0WR|j$MNP^jg{WYjuOw"
        "8d;sW{Dp(>^JL6;e6@dEEcmR3_n-f><E`|x<2_i{kR9!b2AB_-Vvn@HDs@n>+oIZVU@Rf)HW2%Q-M2Dj^mBC-Cz9CuYAd!$#"
        "Erz2-*hx&0O!fG5%kH$&J8+ne6!7l#jq%HwOG^^ILIriNV=|->35_<DIj-E0iBAp<MVvn_^jJoyTOwhm8}KMQiYxyd*mS&Un"
        "xhKEoEB~a|Kidnu45!7X5w?<0Qmi`3rBMG0jwUobhuqr(v?eDxJ%3Tvv<zy8-}{ivY;De}ur{5%8Vwzk`#LGmOS##Qi?9yha"
        "rFHf{zC$n2QmLS;h3yO>Z2uuOGwV^F?&=@JeOde|G2_XDJB;JtSr;=$byF&>TZ#+P5i&FhJs5_71X|FM#nx<*|BMfi)0oB>$"
        "gV-%aD&Bi&6l^aXcOVIDr+igoWhS$Qk_c)z3I6Xa6a+LH27z_qN&FIG#*6if8?;`_VmB^Wtv{H*^XO`AI(JoioRBk||%L5)P"
        "3zQpCLR(7byu*)nJE(jQ52j0}gV)*Y@E%#IGf<N3IvDlBT$kJH$f1x*Dr(f^y#y4&Y{c(iLPc*tc9(L0)D}SbjoMI-{iMN8b"
        "%fcYyU6MUMHS)El<MWzaqZS?k`*8?#zG&nAv+{!4zZP;isu6$txM??vCW-P)ykOGIjg$!Rx+oAjn|99ni_7cf0{v#8EQmYGp"
        "41d<X5HgMw_|*&K+2`$<J0!_tn~OCuGa4x@5KUHGOtD)DkWld~?py1iPdQH4_Fd#HK}9Wf+ue>^4h`SC0^$yo2cI9R$-m@Mj"
        "OuEazyb3SYN4YfA+CWAqR9rPtN0GF*y>xG~(t?C=oTn#{#knqno9!C@aQc|g4$ipDHpn$XaTHu5pKyo=o{`$($_N7EVp_}ky"
        "bD_?$H3CHo-8QLa5)bB|LFkPl77b*7p6WsgJ`|t~z999_ihbqN)iIkNdx8^t90P+-*K_73u{wl5?>?56>O15Uwi;%CEDq&K4"
        "jhT`<+nBHhp@`pHZ`8-y_$zYm$g|db47r+kFz0%mFIGCRjYm6}ua-DIK8Bw}$dx!m#%-!v`8}?(6nR#dyhX!9z0D0flyQ!9l"
        "@MS$ohqLEwg2pI;pSf?mng*H(HVa5{t|bOYV3|n{FUFlg(UJYKg%$ktxz=yzV)LevKBZwoZ<eRBL!HZc;X|uPC?r4F=^yH8S"
        "Nza(raHrTd(ovn*(G8@ckdoaQmGj_+q${X9`4vKECwkK0bK&1lh7gq{$f~jw1ZVU;b~<yY(C9E}|kY*P_uQw305K!W~zP*M^"
        "A_uQPdiEG-KmTc;Qf`j#|{`f6NP9q62cja4M9inOU7xjDek+Y@qWg0AAVIm!x)F1-F-Q_s^rpAw;t+vN^j>fjZ+=i*2}4^K8"
        "l<d!G~X0c>RAIs;_CPseD`Dr6ae%?Iv{6XjQ+W#+(kSA&mC1Bl&dP_-NZSAg`s>^H{?72BI9BPy5>}i}viC(WmoZN=;7})0E"
        "MRvq>?`@OGb#z!{w2eT9&_uV`#bX;4kujCTcyd%3(;!r$C`=f-9E;B;VyEs5@}vwTRi}qceuazKLii#EzZ(~ax=xsIu=9^6j"
        "GS<C4wNZ|Nr>Iy05=YHu{RkaHU(8(hs0~Jew3?El%ACRKDB#X7Yg~hI(b^hA2+S8yH9xoja|91IzsZ55%3GI-bD7&RrCh~p("
        "V?8iovjtWmaQ8U*T*v!#c}R<y|W_uuK<70w1G6AN&0Td;JKLkh~a6`u6)kePs`q5)Z>c4+pym!Wu|dCFaYu?nx(lD3M`Tf+D"
        "KQGAAd3Y^|JRvhM#@6M|$)SV~!Y@H10Kw|QfwMhaas0@Juy^N9L7>lE+{X%j_tDWollduB_*Im7)ZuaT0MmXXxTH;r5iwktj"
        "IbL+zxf<a3T1|SljMfm0Y<W<yMvsU+ukEY*qJ`CsVAQ#82bfB>HA9KU#gj8K}ruD_rncFOtj9EF5pL@N|5PAvXFh&wG(JxWa"
        ";v_r4d~t*bC#Y7(n9gc^_;87{RfLy+=BwDbatRslVN8n}n=qa_3SCm~u7jmh)}d-1qWZ*kdSx8h1U(BdW;JBRJX_{3UbGcb="
        "0r#s8&qO*$mzLMj!U>UsB>p)#1Hr^HtPAk*lbjr;a;z#&uXOP$TY(^7f9l#x>SKdouQY`;GZ3$Iev&{dIE2~5IVuKydMrF^B"
        "~(L{m+m^bq6;U7OSN?+SqkWdmswL5*?&^KUK<UZA0>+N;;v*NK{pU*`qU=fFE4Dj)0xSX@U8J6Rc))v{|WxYEyaG8;&sCAtD"
        "!|%u3AHD~#fSN}s&0Y*>+Ap*zTOZreRI*#+u%u~f<AmxvVOG4%tvCe<0}I`6ueY-N9<Lad<JA0|Y6rq(>;w?oyqUeD$W6s?b"
        "p-iPciO$)5@N@BaQZ{n%C69Q1pj!JSx+&9?yFLb7xdv0E+OV1siybyosZ~UA1jeq?&@J{*<k$M3#nZ+lFu|m%;;Z@XNqd;tc"
        "wCd@*u(Zf7P2PfD!uT4&=b@;MQ8g4xwN}6&B<e)@pqMRGnx*`Ap@N)wAt?{0tH;kA1T`WrM=xL#h9Wz1f35D;Tay}1VvY%?<"
        "v{b?m(+tbTRd%~)MIo_TGW#>6YoOzfick%Df3?CvXrs`J9bsca_R{_k5N3Nvi!-JYR~7D&+1OLs5^WTrS#RDrz5*tZ%?zA+g"
        "45Jh9!O0b!&;4(G?VfyE(|eRpra&2+zBDcZb`}<MaOFk8iMUcm8hO&s(Q(m1~`*lDc`sUbUc07@8sEJfLlP(`~YxZpqmD=o+"
        "eV${BYC>|k*h)*)k-oVf)f!Ymcmxj|WAFmf-;Lbln;L{xXnn%uM%O4p3RiIBOqY#VZ+^dD@l{-P4Gi$f(e$EBn9+|ICv354Q"
        "q001BWNkl<ZQ7=Z~*FwoI@9*IHl|ZNy<4c)F5=SN3odGl?uY`*_V27chVhxRY#iL|r5OtB1Z|E)<>78WW7VL1R%?cA9B3!!>"
        "7pgS^4o7_j_&5m=d1LXlxWEa4t1L%ges3alV%YELB-`upwSeW?Hg2MHRLbAEbQyy_I~akq0M@M71x`I*ZP>1PgRSXo1t{58P"
        "lgwHex^sqe`ALi`D5Y+dM)BOwDK2;<Rluqi>p&A6Zbr^(-ce8w1puguh*q?MvGA#>-9Q~E1mxMuO#gUAy#WS1EOw7-c~E7=A"
        "KYAKTxNoh^`f_w@N)0bs=zw<bJM??XJP?E<$b|6tc8=$YZ-bc1eV#L0y8w_jSpP5GYH~x`U4nNj?eEZaud|0AnOgq_RZFcGC"
        "46UNFbNJH;aV0L#<&Fk2qu?H~OJhbJipJGb!CYrlkRuMQASQk1JTs>n9x?m(q?rHvl11M#6IR5JRs<GFDVKmTAR<c4}*L;>9"
        "?PhEAJ_qNT$Mi=i4>9cg~=}F<HWb5wBlkwX}NnWGRIpibY&+M3NO7u`;OzW@o1oiw7>qmD{KYD;*evG7A!Y7Ze;LOgIaH-Tr"
        "*8P(9MkT782|$TOM9y6yHT96>?1pGL*Pf52YL(D%?N9@aaXO*$eO(}3Wjau0vlO%S64luPD-ze?<4SLgFpNbv$rmdO#v`<GB"
        "GFT-?)%X|+$iyXgz!AQZAj}o2xXVV_`w8lm&(oTu&W9raVW9eu7ssSk`51y&~|e~_9og+)LWWmW;)I(#p{1MojR_i+1QbI&i"
        "E7e2IviksIyeR*C8|)8_HNZ)0X3qvMxF4^z!)pU;Z0^26tEA#fJ~4c=vFHs!ov4fooSr_}RBE<LLAVffwWMQGxqMl-==g=k^"
        "KKX@#GC>k5ANU;74{ip@VQ-hDU4_kVbX!=t(8-}UPUSS@nQ7dbw7|4{qsqr(&N4ap(n-gV=p1DqT!h2XvR+62G$wJY#`>1F)"
        "hKYI_~{@zsG;!RoL_y6Jlgx$&ig5mHM`hWJnGEFm8lFpIcClWL2$C1R(ILGQymSMG8sq!%y^pLHVDtpSK)LPAjAUQdH#o(^$"
        "#Lb7-(>R4j^QdWH&!1h=XZZo+BPX;k4Z5cdBMF^z&lS%c3diqb2pRXP&OPUR@MAvP^zWy8ICF$9|LKf!w{kRNx*J*3L6t^eJ"
        "r4xiCrn#rmi`MGbfR^HR&@ffWoU1pJ3!*KOV+kfu}$z4x@8--$GWuCea!-ccP{6tow`=iTQNwD95(V)Sn8_PEy8kFcPg^)qs"
        "`(Or-~of(1xHwIX8SO-I0%R`SJu;uK*LuKQu!O5}?OKOMZ1G<-kS81gTB>s7ea;)iMxP*Cb0dw2C7Si##Vm|L)p5j%UrTz^2"
        "BktkjLg@|+|J;z+@oJdTK(J_XCZ0Y*a)qwz$W9uqFU9s}*=J#tH|LZ!c_&~{-68n<kAKuR=|<-;XUiw2$Zv-Ji8T?1}R1(PI"
        "xDSjt*6cHt)S6P=}_?|==W9s;j>*VH2mhySI$~@L_Y9fZ*pn3m!dKa(J*>(t%ArFFylHX#^5(gLkioeg~o!)Gw9<2^w@gL2?"
        "L?v$%wcfP!Gm#T<S)FT6@mj&e0*tzklu&lumF-7EF*k|B=0J4LfwY!vD^n`ix}Ob%avh^W1^E8_+_t;|l5Oi)Fy4Tr%PK>iO"
        "%eHr2=D;K@t@-U``^R;`^WhHk3K|ibQQn->u=$!U;8@Rcn9;cKyNa{in0_cIaw)ziGbB_Ept^8EQpGn9@iPMW$4}!+@BoX;p"
        "oLj*HmChx-%g*TxZk4{mh|k_{psC@e_TQEZa~Hq3_C#$Yf9WDl9Sgy$T@_j%uwx&Dn>j&mN*YzKiPg0iui@dKG+`Y?E)B>p("
        "$INs`0MRW2C<qPLunSxXL3i8^FrO+eP<3fNtjWjVscaJ42R5>7<L9(e+zjKYT>zNa}fY$Eh4V0UL%{H(I}aJ-!1-G>iQ<%Q%"
        "|$ocIBk&tQn8M4Ej^Ju#RSyRwmGSMttq9Y5X+(S4VsQgxD{7&R}R*FxgW_YrVVhPL+$-G~bp5ct5rk`jgM7w!7<s1sBs^4O<"
        "T01_5ar5FNkxT_UO4&WyH6?LypJHrbJmJq}#lshG)j5|`WjH|btpCz2pg+Ue`XScY0LRBuA@+XR;M$cwc6SFjT+h%{J*=`4%"
        "bX|T0IS&=t7VFQxQ8#lG6dg-OY`h(i7?7gJD*8b7-aX8XUIzKp`L_eJ+%{&VpC$+YcZG1MuE{_fGd{*O!_^1`@5_jl!&O>-<"
        "J5!!yln~zrt%*Q~b_v)i{-I#>cN8X|B~)K4h$1EY}D_a%WBEU$POd)Tkymf}p}JC~8cyf2c=wNK4wplY~kvi6E8`Ns%G2qEo"
        "24F}dG!jeKNNn5tP;>0<TG;+T<0wO<pVC5>det8!~RZ^PM7(>PDaY&vg$UH7xDl5Gf`0Gt8|7bd&fc!E0rJwv(dS5$(LtU#x"
        "W+i}CrPo#?F8#R9m_8pr;FQf7UJ9;eOD-cTa$uLY#;*h8gTdtY0tMpfGI)bD!?YKV*CQnu0|KbLNps0$C)y27B&gNWcG3F64"
        "pXJi)qQ_%h<|c|71oCtn#33#*YpZIVXpIDHWg!MrTH*4*%8_$|Gv{-OlMn?qT7*1llY>_(5LPTBRtto#8&c3VyBT>xceEeoJ"
        "wZW?$t4_J$5dti&DEr?8+G2WnL{47$g>oS#X<o>otErWiae|<PbETrf09P|o+S}79?&}&lU{Yy7;7p8OG7=``4l5>eElIF#S"
        "^EMrHP^j5_jwZJ(D{Ir6`Hjr6XZc1|05RO@mw?y@4;nF}Z8jaxFhLT7EbWHfv0=*uiFnZso9qW5JDCrJWjusyV^ai;r4a<Wc"
        "Id;1B~%Yg+@GWc0Ch>AH{H8nXnUTTd~(CJ_o3*5q6A#%D<49C34o2FHk+`^eMxu)hBtJbLd(I9^V0{noGGXTI|5_{uN-4&vT"
        "T+`fN`tnqO9)(zCzLf6_792WQ)2kbzm$wWj*WeYyT_;$Q5%GbJFXDi>)M|DY~`=u8fLh2kstjj<&*MhnQY`0@=Vw7DgMI@&$"
        "x0z#(((rLZaji>|!$c+ZwoDNR1%|XlYBGe`5u(KrisKIu%pbv9AHge@h^R}(M26_F-=N4dNgYf^I~etb;xuuc`bmPqD`f%3g"
        "HumsQIivh!U$g7!YfnMO>X=s&eyV#LVDGf)=+>J2gyX=^Xgzvrs2C`9}_Q@dcVKOWZs?57Vz5;<Niq9h-F@gkWFJ|2`6uD`W"
        "qc?hc5DfMQy%LzQxv`%@4+Gmh2^)K*3n&NvH!0|EI=)7Mbh3%~(n&I_S!_oLBwvNFIrF1>hlEacIzkA4jJ9NB*bO<lW})gha"
        "W{ty|yjH<O7@j)jk}{rsEwJOA~6intfx-Ps@DY*}EL`*`Kno|0L9>HTql^~?lhAKX8}{i7Ubi(2LApZ~clqDNla8)0!uc@F*"
        ">t)x8c?<ZKT`Tbff<}36EExz>S3Fb@knr-f|1ewGwZd~2Pwd*l1?d<A$UBB8Fr>{;;Zf7(Y!z&vM_Y+iEf!D6Qf#3S-Z(0My"
        "W0~^fquWy#^BLyzxc~|_Lh-wkD#GiP<|T%G>pt(AkUAdNhIhxHFL7dPX5#*2`eYX0NU7mc5Mt$A{OkZ~n=TtHK7Kf!tn03}P"
        "EDIX-9594fbDIa-*ndq_%G979mf@CyQ9z3hbA;3W7i>Nnj=ON+15eXa4j5>wnM#CQ+MM@-IR0Z%JXE*m1l$&I4dQ6QcIn=$@"
        "3-IPTY8$P~<eYHeGsZiHD$b);R}m6QpezO7_K$g38=Pqa<Ev6Y%78ijxzH_~jT42aaHD9gR8xO3#X9<q+@OJCc$$+s-FZ4+D"
        "WDmJJ6)(+Flr-P?%h;!ik71k(oc(9pgj?5lgRVeqRmlm*W_nGmL;&XE>Y9^2L`BPuyxkjTluw?h`erMmV_kd^<Z{K9oOQcN&"
        "vP}Tv~EOiy++jz+G7KM|NV1N}G%Re!<6xW@_5(-~TNna&Ik7bcvj7>6w#8}otsRZ4fvY6_Y<T*4bN^37Ci-WJ~vmET&@M9U_"
        "_M~&ftH;9z)%Y`_N?Qo65GclKmRKA_Pt?{BVLScGAC-#c0zNH4(+2*OM~*IBT`Zq>2N{cVmh_R!q33m*jQC=l{|xX6&?E@zN"
        "T{2V*S5rXT%$=JU~&3G<n!AIn+Isi6JULYVbsU#U;Z_`_6vUr*KfRzwjN?W1^Ur}Nc;JsMc5?f8)?wCIzagSn%dkAh~j_}B|"
        "-vCHE4r_tE1BrOv}VR`_bLQ&O22!f9lbNEFs!DP*;`X;ypR+?mTUr9~3Qd-u?~-5E^pEvPwV#vsWT%QzZE*+SxrcCm$j@yNe"
        "`S0L7eE<JzQI?v}V_2%KeSh`j&@LKRxn>r96)ZipnOFUm}|M}Cj!wJ(U=C-N&QxUYLH>ms7LY_g)Fzx*c+!Mt^FRXoBt>fyn"
        "ILxc%W(glJn#|R;A?O(ysdXD8HH3<(@z?@4(9AjPN8#$m&%<LdtB1yd7B#ZlfhfJ|t&rQMjN<5VDFvBU!?@jbwhk5aUd~t)>"
        "smx@I3h?6maz*jGX#P&H=4(=rm6kkAVADvY{(NN}eH@$5<PcIG&^g3|BYH=f8S1y`bNKi(zxh?%UjIKRRwYiSYutZ0!*mV&g"
        "+KpgIfpQjpexA9LzekteCyla!@WmDa)ua>3;fN0<IiD#Ji=l&!x6=H{XUAez;N8dD_^=S<8|^&-~G`YeB~Ff;?}DNc>C=~fH"
        "$-=LY3k2r5NA%`l|p|XlnDB%!)N0Jv`Oi9gZisd^yI+gDI}xyn^C`hj{DtucLVD-&J?^^K4%H&g^vN9FQIvkt}!3=F26P>-8"
        "r2>S7x2JL5iW?2?GSo`uTMltJkdGVPsobC`@&s+G`e9HJlh;d8zUM0t9-vKu<nIeL;RJMQo#`i-O-c?j;}^piWa(E6u#q5t#"
        "_hmg6TBpHLJe;HmNO>B~uo#-QPu8e+N8fD!d+b4T16$^NqfMx`ITio4Ay1Uq}G_yrqR#`xafSq<}5^b5Wsj-O8*iy8x5?m_v"
        "XfrPpXR6zrO*Ptmo{bOTXID1)v_q#+og{3Nx9q=FFe9>4E>;pF(1}E!U*a*C&I^%92^2?RfKeS{-G(X?sOwa1&aJ#fwJ;d4-"
        "F;I_zw2V*sfS&j0lQVCN5*pS(2RarHf$NhT(=Sn2|=KfR-CY;X$=>=+`J{SweqZFxm;&j#D)^t?=eU=Z6rw?mOQhJi8F&RKb"
        "wgW8j+v$T-zk=nw(p3sC+2v4im^cni}_F`-ImG2IFCGh?3}|7g=Xy(IBllDGKQH$nO#c@urK6*Fb)4d4;4uaBb#W@H^pk-WA"
        "(#jO*q6{fs4JCq$uiAMv=k5AFk>H@>*`e^W3Li%#@vb`1+ZkdX}<uR`gSXguD#1Nr#{?6zexCXJ*eyy_m7({JJU;U6NM-$7W"
        "X2w56hwHSrhar5;*i<e&c8f)Kpbh41Z==I$giwsz-GW1#d_G?MQ*bY~kQaNpM!1w0-AR@zLc*Ee^S`J(MEk^|ArrD9}pQGaP"
        "k)yk2DhX?|wLVTEHA+gXp+ZMFhdx?Z+B*6@g?P+lY@149YT!=}#zn4As<_9<5M(DRQ#MEM!h3WF$@~OynF*<^^R-Y`c4LyCS"
        "RlZRBBo`Dz2zK{XL1d^CY;+R(=!zP5QEVW(ZP<;|HWdCG;gra1C-_+s{zKvq0e9x7y`@~o0WySYRh$j-Z(+EW^zY_BS6%)n9"
        "yu`(6cV)1<9n9K0|*zM8&mVI^Lv18r2oIb#CW>6Y1uCjpH7oFxI*cy;`<q{A_u_I6{QKM&!zro#8m+F`I<avOrEjaoQ#&i8f"
        "lUZ<ab)(v(mwB{e(`t5s^~UX+Ta&~^1$v%tCI3;$jy8Ks%B3}t0%^t@j;U%7=}_{N*~u>FVHKMK)tVyzdJox{*{<*39@x^&a"
        "T@Pd5=-YMF8>5|q|dtdF9DCH-~BsS5!gSSEukX>r!IL0;t8RYXaa&YGgyj-#~sFnz|Xzfr(c$DdO-B62e2G7q?2SiCJ(pX~@"
        "0B`LACs~cVi^qK*pEgG09pmWv3n7h)S!^VeV*pVyD_#2BKix=@%0y!&u|m`IRB@6CS?982OQ=RWGYcjrWW!+}!6cE$w+zKaR"
        "e5~fbZe~}T{op;!#QNkIRHsAsnf!=ssxiZ0~DN_%!>w)pRi%1{!Q|^O@4K8iydSgO2G?70<~-~j1VT|%OyIU#e!|7+nTf7u{"
        "*-Qp%5D$f=KwTT%!}Gl|bz}8>h{DP6+|mChfozmlF!*WRnyFyGN*Jy)BR6k^wGcgUQbo*?$tyF<uiUDV;u*+LB2Qjv~apSY<"
        "<!#Lb4pu2Cm&t8S;(M?XqXG!@cij#+7?OFoAQ7t4m0;G8#GSb}=~dX?jj*|ljg>i4m;JC-a$LE~dJLzv1kUngul6y%q*4WiO"
        "W#SEM*W2*$@hw|P_Q?@D>##?Zz-hLQ6u|ZpK<PWl&j0l?i@f<mqr&)>AQY3+;8g~Nb^EfC@S!B7ANpkM`euPjONcP>k#FPI`"
        "vteoE1hfh6L`idrNQ#q|4DB-s{bjQPH-#7jo)8oJyACPY1pSJ^#(B4r7vqpNLF%fOF{yR)ji{D_b%#8hKW?bF#--g_7fiYu2"
        "`^H-k~-}H*iCDHJZ|Nb96*KACjq(-G!zmgw`f;7U4b`87#!jKxBn5+)%Q^5AE1{|6D&Zwu5fmm<9HF`CXqXq{eu95nD=#wbn"
        "2nX*4XWZXdAvC#TfY^xv7xsO=kjHQngC1O|#6I%n4=e;IwW$$xZz%$F|Ifq**p+ZQBeKD}?53MenTxqNQu+8^>eGnEUM8ING"
        "K&R82%VdVYhUPun4uDo;_*?xQ`u3vd1a!D<e_F3@E5CuOH#*hd-lP<p(6G$1d9L^1hbqX#whs=yOE7EC4xc8BO4>>^vPu(+F"
        "Hu}l#q<g2lv#Tsl_zT*L)KO9K(wRD6|>SU4NKORn`^~FYjg1$>Uog@L;H9vodK^UvFNDkTF&JO0Y6;4i05J&8|ws_Iq+3jWx"
        "Hu7-K6=fufv0BVs*ENwCqEb21+$0f_szyXA0+TEz04<x6QrR-`J^K9!J$g@)#t{U_SE)+2d0k@EGsXKh&71_2A>Qof?2w%<K"
        "6acV#Zs;bmlSmK<gfpozmA914{+~jt$Y98eIitSymDiR)8jMg3x4;zCwTXRsW5dOR>EkA-~LN);^wsx&Q9qFKs%=#$0r5u-d"
        "~AJNIDHUU;SZ>S6)8Aox3Nv_40K*da%OLqa}9t_e|ir&GE{uD|qeZ7$-+FEq+Qm@!-2ITD<e_3LoBGV7cUhHpEL`x{82%K@{"
        "Sf-}%RQbo>r_h_U<i{{m%l@R3VtXJ-dd(if^<oSrJtWkVZdk0h6(#C0q({<4h1M#>T)RbxY%!3S8RoO7A@dW@SvObth)e584"
        "bwkD#;j^P;nn%a9@7qzMwjLjd1j(614t}#!E81)J_=-5+fp8rw~A!Ou+SvR8-BUSslB>=43lbaxJ7cWv-A{h*IB3iB&jx1^6"
        "N-`6!<=%D}Q+E#C34#zLb;P6tBUsuvL$cdYbwSPardi{XL>bhweOc@k1|O@DirvE?q)oUJzOdizcn(rZaAf{-o`^$UHn95_d"
        "tVI!vJWA$DHX9hx%f>l%9bw#Phd`;i<@MjYf0OS7I|tWze;}H{o9-%JFN?s+-$mHyaW|_A|mH9nF^3CYjtZe$kbJV0a2o+#B"
        "4rQB0ZT*5Vt<6#Y*08tU+|P86>N+WSkZy@~XkAVwa+gj&CJ{S+!S_zZIY)vZ?1A;h)Kof~#u+*))5&dnaigqCymc<?qvYS|}"
        "Y)qxMILBCkS3*#_gaF|((-H#`?Sg*;lfEvFmF(n^xl8qSVQ8M<t=^)^$5d^XXl%srqhd2LUn^XGol{IZ61-4izl=zAwrOkAT"
        "JO|igo{z#TCqqxQ(rl!~uRlyT_i<30P8*lvzR?CN&3}YPLdx+f~@`g_F!yo)3oX-Ckr>Eb+c#uo?ENaF$IW6#&pZ`q+!yD+|"
        "?BP4#{d@SsKlo$pjK=ugzw*1de(fse#UXlLi^GQ>plLE39^OMkpT(U696mh4y*m%#Pp+Z8{3fow`ir=B<5iW7)70c;Y+e)N>"
        "ke$^)CL>RE){-~q2?af+|V6dgpRo`TSsOw{;Tu<>rft*4;`i9X+x{1ixUpXrS%R^`78-CZjIPRTrAP%r)bh6)Qg7*vQv!05|"
        "iCN^3@TVbb<Nl40CodMk9pdfl8KHRU)k`3`QfA6f>nQ*WNBp&dxAhrReSNAw1YYvbT%l^$H)}zK!(k4A*-Tc)gwuL8NSmrz3"
        ")NgLP4&PBS~y4Td;8e1yr)F5Z6UT@3ppjK^cGv0j|uXfZ{dwOFs_$Yx8ScRQ1b&~>8Vdk2?HUyjJS8eZ(M!*W_DTEfE-11`&"
        "}JmB;OLnK7yNimS7R47b0i4z1-B26ixVSF7TE?HGeGK7iUcxR#*Xqr<Ldrq)kEYwj+w1o{MNuLKR%F^VrQ<7d*=Z)(GY&qEQ"
        "K$MXhg;q|p!{GkG74&v}oTm4Xm*iOnm@P^SdMwk8P?c+hUJpk{CEodPiYVs6D8(zU4srcjAFsST0doxN?Do`6embKQ1*ITZ&"
        "Tqs^8xBWk+7tBq3676vSfwd;_76~csbWo!8h~RThxh0aH$X}R&8O~PgXP-8y~AVVX^TtyLkx#K&0T^Yw~ue*?c;ZFb8sEM`;"
        "7)U5j}2rj?+axqhhE;)lFNG-+y<1pU@aiPfvwniu#iD)Uhfh1+F3Scg;p{wpd}hT;S5)ff6ffy+yH|92rW@@~lP7CJ+Gq;Si"
        "JEU44#w4-Ul@CPGSp;Kq#`<}XTAb~14qXe-@wH4*TY)DOUeUS-XA^cyCypeo$?>NHs$x1an3H0FKQBec_mLHy*^utUdmNgT("
        "Dv;}6tQpYyJH6h^6T-GOd%O_gHQx5f47=+J9%<P<`SDwh2A<0Y7j9z)7U>BfDo!Vrrd(H}K29IlVcI5><N01o>UL9GpD|2qW"
        "=k^W!xbcNbUvwp$XAVnLH)!F7(RIBtK~Vi&&+V>@QeJhPX~W;*@Yp6}yuGqE8z6Cl=vT)@MBN<WA2k+dr+RKxSb*y%G4}VV-"
        "PKcv*xn#kqGhLMCr6>qFt)FIIyKw<FnppD{?i5`(k~Y`_19f-j)<pQfGj!b+ibM#IwaL~I<k=0TE|(XZXip@Tk)#SO>DP^Ao"
        "EUJ@2L~T+WhSk8+T~)w9O>z4j}fNrwKAX@30boSJ=1WzbQ9ZxpI2?5C<bqWvKbl`#3)N0CBs*?l{I^Fv1&`Zy~*Z2Y25;!KM"
        "8V(C_ac_J&xe4={c7M>w1P0Bt+R;q(;4{uqO}kFp8y&YipXi@*D;_~ws(U!{y!uGiQZ*EoClO&s4|Nx<^uTbB{#$5_md5v6m"
        "LpwDI=%4Lo>Z(hbxc8W)fLp*%&A;?7??OsKVM4fGZ6ic*})->lRyj?d5%i8Shoa#Q^Fh3qwQR79kpsx*@QZP)X$!{c2)^S+R"
        "W4mj)*I!5u_&m^W?!M79D378IjHP|fH*w>LCYGpXN7(5DyMqRGvBLD^KC-*-V*mdq@6BQ?P0#bN=ij%p)v3L!d%CB4dYZFv6"
        "Dg6VNXK#n3y}>uih}?K6a;~R+}R0|n*h1-W#XFvxp4sBB|!qii4!PsjChG`$(9t6qBJv{wYTc(+UxA+{QDL>@Av;zH7i99DG"
        "An3G<%t<Q|J84_r34)K1(sjx@RIxLg+;yoE*dMBGeqrixN}vwz33qlA+i2;rF`GeFyO}#H!A*qR6H!@zUNdE>?4#oSz|@FR&"
        "K)@PZC<Mt7ykYQZ&`YN704cut5q^IB1*-0cm-M0GM>U}Iwoz2O>W<B5zTxl!jy0<A&TW%Uqi31$2(NO!K(iljyGv(vm<8lJ|"
        "%z4ajDGfxhf@CkV>bVE=uHt>u9q6e06Tg9i0Tr8qj4C<zOxq?naCX9tTLH|D%RQ&neq-B~Xd5DcCRg=BT>&(xtQUsbNuKAt+"
        "#v)9uIadwufBE12SI9QTIDDStVqS_ZM>p^U?b?4fLBK*cW!`6w%^O2ieAg9j+;YXjXFf?V8YhA=b-P6GNu$xRShCR4;W`R=n"
        "$JUM^e(IlxPc3u5?Ps4Pyj+jF8#*Hjk7UXWKz7=2Dx+vma7mqZ>{6vG*lelW~$U-VV2j3m?_Grw$tB3u>MWd{t%H;w8)_-93"
        "<PD;>gdaHr{9aGmB!^ZxeJHU%<<zq+RQ-e&@B|byOz1iYF{svx1dnoGk7r5yf?iKEivC99$Oee6PI!9Lt8|DpT6lf`j?PM1!"
        "S?mV2+wy1cT(_)+%qe-n<&x#FctrP*~@-SS4}NzKLdiZ?hPd@32$4Ni-MiX4_^&s5B=%U2K;rbKB7;={~0(xO#&MP3Xmdrgp"
        "thP2-lW0er})oaOmDKjfIG80cHvC?Q<g|F_W%i}}z;g2B{A0-!mGB@Op>rgk`$6=HY$JVIw;G^$cj<!gkl1~a2)w`;PSZz?M"
        "j#1sdqReuUBC<&GyrW)M)R`>EfS4mjiNK(al2Yjyc}C)<2i@<Wb~-2-Can1gv+z=tsQkH9J|U4S5cHxi001BWNkl<Z`E2B7$"
        "-~<em*f_-9gtjBg><qgR6*a$y5PE`nW&+BrjHn@%BSMuETE~9J<89Q;BIA})PRYfda&U7)S_GprB6KT^4gLT@#$CQhaRoJmu"
        "fT=J5YFd&3Cd<+1c90Mo&jPJ;0N*Lp*!*Cc1WxdS{5LyN2aOip3%mYlKyC0`y&s&SnTYCi<PZ5dG&%ACLB#l;GmUJ6$-wh3~"
        "!bUA+3W*YW)E?+L2C*6pEZ#ke?lgo~r+=y*E(@&@WUM7W&6bD39YqR4eox_<L(_wfEn1tT6JmWTxA4suj#2zpV}87xO!dDXM"
        "}v9s}$LCDm-uDCivt{`$N(0CznG^VTWKZR%UZC;6sK1$U8#Djs<L?5agCRKhyy~yQtj50*uicrqaFpVa#(g}P$f$bT{FG3tJ"
        "GcwDe<v9%9gX0BA3LRk-3R;%dIfjEZbUQt{_nA3Kt`0rrf~^f~40`bV4wBO|EJt%uP6z#tct}-gDP(_cwhYkL8*37oO0cmiD"
        "?y*iIz^afGS#p=U-{MXS!a={nOJuRGUoK7RK|nLlp{v|%8`^xdCduj6npaOZ4k4%OW7!pK0vguPHTm5m<F=K5CtibH5$4)HV"
        "Y2sI5ulNc}KkKGi5a+g#MUWk19fq&7Uf~RD2!{Q03=S0nMUO3Xn=TZ`bJ@E!{z`xWQ<%ra%O+d+R3h?gidE{VvW%DW2}fGH`"
        "hLP7kYDir@diL)?AwWjuNMz7(#vZ||yV0~x;Zr9Jq1io=5io*vAk7=QWRCK#kmZ^Ofb3t7i*?rkCRa>QYXva)1?v^FGSt@vT"
        "go|M~@YcB~26>xmEK$O&SU6Lfj(eo4h(l7li9$V))d_HNKmKs~zThK5^a&nHSjPZZ{pMMXp|HT1@556svB%)}_ibV;Gc>aip"
        "Q82-RjO!$`p((f^^(e^_DUd#^=m}%R8*9hFS48|~)0YI3LJ|^)stNrgS3(fOQarxtVy^t^XgFR~7!HTBo~+`iF=;1Oql!L-j"
        "9m$4u8sy+_&1Ei|Ix!#g_w#>5LaCmVk8aA7)r$}5Ru}|%_5DnVUC%Em!q+2Zg^*{nd~L$Q!&ZNA<#+a)G9be4P9&tGUbzH*v"
        "Lw5YpQ#aba|p>jCWDHq1^D-W$A6Hp&&GJA+NlKepIC5k1L<*CvkjAS)lk`5*SNraa)v0h1K}|D008zj`1Ax-&q7vp{mX=FNP"
        "qb%}7GJRxWx1fAbf;xm>s%ABO8A;YcqoU|Tv|nqsy;SF+EVf=~d98d<wwHVe9hOOuDh5s=tiToG|)G;&GaybAMH*R|mTT`Qo"
        ")Gn%k=6Q!Z+%1vJ~*M!Hw#q^5Hcu6Sb`MA7U+U&=cKl#bOf4pe>v@7zX99Oum6lG#}p$uP%5=zFT?qf2aVRAaf#XQC`DiAJa"
        "m`+B}bIR^t6ia}+FKr{R6PQ(o>DgoW_D$T`TgRg?#xzXOcWxqH)rd$0u5*khr+E7GO}Iva`Fw&XogpX(FpC`P0pOSg=I8tP*"
        "3W+fak4~N8_;wMSz+Vhqvxp24ti@YZf)GcO51>8(=vf=mO>_!_=1|&Pd`4+SpCtC7FoQ0TnbmnQ`9s#HOb&toXOUMQ1+8cmD"
        "h(;E>-id)-M)gQk3&KD#)j!7b3&qGido7R&|c#{CzAZ=jd4lwmbvqI2fN67+;LA=?17W7C$81b0k#=GQbj*8`OH=hih?67s+"
        ")d7pylNVz9jlr{m*b{~5|S#fINiib^&vaUyS?MzLxmE>Na4?aXB3rvgzBN=?VpM^A-EbnEtuf<|17M)LU_$A+G!lCWV{4ot&"
        "At*sD|lg7f@w&2RRk;HxokBeu5#UFnz3(}V7Lr$0^WU;AeP%XPGkVK&%BLz8bY|yyq%R1lK(#wd^qRF42N;2%$ueh8PXp~9Q"
        "K+053ncu3WOCe_0iTxtzVoaEbq*T6QTTBQUooKwi1PpTM=vGgQ4RTNE^F=PQB?SG1zKeWcC52O|6t6~|NdZYQQq8EQ!bVm54"
        "f0A9n4%$yg=}b=tL%R$BqHxq#!W<j2tJfDdaR5Na?M6zP~B=vq?9b38ok>L7*z<PS~PxTS8I)MT!o^NV~!9n?bOI^9Saud;="
        "Mu1SB*R=WPHu>Hw(s0az0I%HlwCmr18q|`O}V;qsaZ^lIGGNj%<J!U8I{zOvgq*)-1Xk7^cc39rQ5aJ=Zu0u;HL1K%YXDf*d"
        "uq{$FyV#RyhSTmCE_=A|@M$oX72R6d+?yw<T=vFcS}!R%bpG=u2|QW)h)D*iLdT0$8|stUFZ!X_su78!A10k&46ju%L2j>t0"
        "1^`ToG)HPKZ997Y?iWnL<BrXPA0<LFWHVl8>b&V2J=~mj9g^$+LA6lwE^tV4P#n{J@uuncd2_I{fh=TI81&p9yYEhEOf$#zv"
        "o)Q&5Qrsw?9eVn(!{*m;krcZS@tTRHL*>Ir)fc%TT|ba+ouh^%O_A26<hxZ=TXGW+w`ZlMy-uuG#bSeCG$UwsxBNv_nDSKk_"
        ";K0wUV~OXadYSA6eoVQU|7;ktL{*`@n-zT<5H6(S&=Q_yZzZMw)^qll|9I(9L>1#$2pWrt{qWc#R|z5R8zKZ18xU(VPb91z&"
        "AFx5YNAc(eXo!PY;mICs<4uIDYmBQRJgD(6P4e;Pm_i^YMt*mzd3f(M5*4FMbstJbHqI$HyY3*xOr&Yp{TDVMdNr=T2T@*x!"
        "J^wTC2L;cRq_zyH7dBOw$QnuE=~7jg6U7jd!*@%_gIHgCOvEHmJ+2+<%8;6z$|hno!*Txn|y^;17uVUPscbMYrNhmP=ae>LW"
        "lavv(2AC(>WS>>WSDB2K1YHr{}-86=q7cfZXuU5Et_<QK-OYC(`K@R7m6D-b-QN=NW!6uR<7fuZOAv3SBN(&LWa76F3naRn?"
        "Dq$N2Hnui}U*>cJ85N!E@8jb56zhXE?07xYG)m4$o+cfjLX<?3G$9c|!q-(pU<rMu1yEUwiqSMfY;9~pH%+ABQoIjY%=7!g)"
        "k?YFbF{?*x@P)?4Xf)aBKd@IX)*GMMPRL(aT$%OFmSE~1#LQDDddgBb}AQH7&K1)98*dniwKUC!7>|uHiSxHtrAt_nHBFsD#"
        "}?{wti-+?rDoL8JINBc%EG;EmbCFgQPX$rt1Y+K@?6BW(*8FCiJ^~eDG|AgQKw^Yd2ol1dJ4WFYIE<<cj4IufMv3{iCsf3MK"
        "C?OGlAwI6j=<;^bWM;q(A^@7<JQdbwC&^1(!b9Hxc!-2gq$5PKin(eTwT-I1_!y-slW{1i`~g?RjEfjD7~r=odq4JFt5i?7|"
        "r#!iW|c_ioL`1k~?rOIO_lunzHfBhT(1Ma?b4)=@yzFY@hBaRrC%NXPNqCpxJTBwQQz6lxEOgJw2V3*-jpLnR;PgM-7LlsY|"
        "C{t$Dys!A$?KKghX=5VK;){C=MPl5;;%Ft`uP7~423LaY@y|-B-f)##&(H?G`#3VzzMr2&WBjM*FhzA?G6i1QM35W6s<mYG%"
        "Ge!?ve!f&8qIJNIkHK1=gBfFRWM!eR+U3P`DhtzBZpBXFse*4y2^42#OKm2)LIXgv4K)!7u#5w>Na$C7}B{IvY3%r{gHC2nd"
        "`LD^cF_{vvR1=X%^3dcwH71D#(%#EEhi2X*AXg;t0#`uF0Wn;xD-ED=D#xXi4Hw$;27$BIuJQ()K~O2iK+9Vr%NmP8CS$yw7"
        "__epVy2Xf`_e*@XNhGNrMHXy9*Ih=ulcwJEkmm>R8q`1rJ~Q`BD~k5&p?nryOpkOYKQ$RJsge7$SYUd<h)#)g80TrN1WCR~1"
        "RgX0JyOFm2EN7X>*qG|YqQR*M%5UY@Ov@FXNkzzH_FC@d&!pUeV=cwm&(CIjE3<rK`K=U@>l}q%B3HFB-EQiQ;BFog~U>jk`"
        "F4;u7s4+fXVQVcz5taz!1uU<^OD}IDUW{RtC5DpDU}3$}#agE;*M1Sx%EE=~Z@}sf0K13b-WTC+y#jBwjo*Iz1Uri}+<EzBI"
        "HnTelqoGR=pNsZk59t4L(*?ElD&S;q;C579P>v$r1ALZz0#ocEDkO^{AQf~S?L^Vw0=clP-vK%7SN)=(m5g{jf3b=1|wTS3r"
        "`UQIReu|62+KL&M>+-gIxlS-$fjAwCKX9&1RIyVud5c9IHhsL}-oS?1ly>2;i*sX#|h?WQ4P`GX#c(E=>4^Cb3C0L?vOL8JF"
        "R51*g}AL9<w!&m%|5CDJ5E7$-6k8ukY`Iyyo(=-~G4TjFq^CM(QlOWCB!LzF(ZiI$Uff#$1@4a0ZQVS!`l2zj0}m9`?POW{t"
        "{qP*iZ@C1Q3kc$FX#p-C5eQBK_VkPFi(zQQH<XK{>hZsQTN;sfU{AQ)+2)gkMll`SZQADgGS(Q!GbxlFZKhwg8M{9%AQgQhE"
        "3wQ3wf2%}!X~+oQaw04f)x1$1$wjFjbTK}QqzGIa1UNXHs^(7I<dw_yYL#P=MpDcMJsqykH)~-uVF39O29Yi!!`gO7o(UrI%"
        "ptw8?!fmdEaw@fr$D$cv7D0+NIn_SNE&?ed|2r9eI&?mI*X+k<v5e-b>*$kLf*vVqsQ<z4nQ}vt3wy?gv5H@D|}x>ti<4&5p"
        "(2s8GPn{xcXVncjLLpLyG@v>pRy932c{ZLKU_uthk;Mm80cJr_)83_9zr%gq}QCtJO;U(KLtl9x~3j+^=N)ZN)Ty#tt*hV%T"
        "6D2R&4H!gGYt3ejpN<h<?OT^t=hmyUDq_FZ(lL!@HPnZu?FC~xkjvK1so9;lY0ox`(BB+EI{Xad7XVU#O47{jbnm}Q7GUZK<"
        "p{n~)x$%sZXh{X8NsD{%>%;amT!cU<>?V@=FPpGidtD_~ie{{|N(}Ilsu;a5smmAlX#vVlcfn=;AE0-uHsZ8Y}SJ2&Gik}7w"
        ")|Ka(xO<aeD@p(s-~|fC4>21qqc@tydA2-Q9QCCMqe5nK?j46#9VTK1(^4thaK02Or(R#WZ2FD~!CEQoT1BBOu)-TuiUpO&)"
        "+jI4hiD>#uIi-re0+5Cl?PW)vK$rFqGCB=z-WXHmjwOh8yhy7dJnwc$+x&Z5@;_>L-xLou<_njf#M1Q=D`B(qux3{%5hn!N`"
        "|FEiLZE=7M#JBlxUR}A*@%zi3)Z)u=+FT;XW=Ny$3T$B~FIp$kT&4x}6P7&LW_)U~4`stZ?}B8M=W3+v-3w5@f3gr{M&*ch^"
        "J}=U5JgT@RjZ;o<Y=I2%u}zIO{%T;h0|!0N37k%^PT7<;dL2m9eeV6YCqyRJsYFyMJMaz<)r3385Bn#N73O^9NXAboXq#Ea~"
        "67iH?XzeIsAt2}j$xnW3xhZtaA`#Rolmv7}Wx@@AUEW*TWm1Jx_Cn4g+1j*tEH~Kd0_#Cs-6U0%9GNam%<Es+WIF|ry8f7wy"
        "C`~e~XinM`@M)aDDr%%rirB2gP9XCvDag11Zw}V6VFxhd9QrbaNu<NlL}0^^ZE0eOPSuu}#45FQfh<X|n9VVpFR;13g(QyE{"
        "mvwim@#RYG+k7{b*L=7MxvIl6O@J4GR(1c5ExAyQJf%;BjiNs>PoCqh~)A5Qz6agJB|~fqtrg_D_XRy6pmSxr?S3eNi0GM$w"
        "TFJX%K#X9u`WfX;Y(0$54*@GUhDl`=!<!DbO0nc!h$hP294S@T>(tMY&$r*x1>@fBN72Exfh(r$U}ja|hFiC_TN<I3~?RJYd"
        "!~yiNt*Wx--%GM<aaUYweUV`hEk5*Iffc&IYQL;<$c8ktZff{rW2m(J7-nJii8cOf2ZtE9%^DaW`e;;6<fW>7iRxGuaxO%iy"
        "Y()gPh!x!@vmLY@Z)ha=?rI-rSxSE9-QAjoi`3bh8-<NFTiT^5KcV+$M`)4*X*?P*psLA|o8To8DbS13$v_pz7X|~nmLpYe?"
        "l%T61dxnh*Yo^J$6ab}p<m+0BLT7#LvXG-q5ka6ZTq(}EJP*xJm)~2i*rzQFf3lqKpY~yT`6*n(hEE;=FLbiNYI26~{8;9_J"
        "N~OUe($%DWEwX6CcK^}W6Lbl;5vQiC6O(5804CT(CZMo7Rk(AuTun-fq8h0WH}a>=)k4{AYt<amXY9Mb|D2=X?9RqeN^^3YI"
        "@?3Y$!#Tau5@r_9muDy0ivGX&3m9O_e@!J%2id*p+#tS`peC`@=W5DwaO!M*1kB{EEx+p~9mjw8{p?Vn98ht-D$iL~^AlYD{"
        "3+&9JB@lr90kjlryvfwOQ@m`ocr#Rugw8pBZPB^4O%isEV6kTwmo4^v}TmtwVwKEwgwd!l5XCV^C7G1#1k5Kfz;?Q;1LYYZ>"
        "u!%Rh`bfC?+n`5GeaIeH3jhgZDT(D4NQD;hCDTfh!vguGyw5}bMN)%E{zHf^%cJM3^n+B1i6uxf>t|wPW-e+61ePprX->+Ru"
        "65`d-TuTaBWLHy-gF=GZu3wc}VwKVUTdU$Ee^2A$tH!DA=)X=<kTb7WAyBU1StOZPI62<Olec~Y#_A22*#&&3i?T2=na1e#I"
        "#?{`h{7=pJ%r;kR6W9jS6{?<3e4sSMxzO~H@fI{)>SbpqMaTrw}<(%#5@G<uHVAOi(kfXeeX?-7A1~;@DwMrNBB=({dv6j-~"
        "k4`KD0VQM#E9VgcI}u_(&3^xDGlUMDa>_*fD2SkjM7_uFl)%In=ODUQ{&(@*FmQ=XGy3YY`5~8~6w}r8)m9kxh*^dEL0KD9%"
        ";}M`P2<Mv~m474m3?<@g-s_zCW9*P=R27E8n-3nhvPYFL^Bi-i*TMs<ZGk1<<?!t1GMDPyyUs&IaGf;vl3^*q>R2U^Z1r-Em"
        "g7_P0OQ|bukW2B5U(@f-Lh-tV)MygtewgJp>P~m@kM#&dSi9(UkU)DGujp4XH*6G-v7C5@NK$m%wrh`=$BcIJ^?~Amq5f(X;"
        "idH%tJ+kZ8U^;YPci=e|B2&jIrvfsE#h!^?g{e|urWRw5$ZuT9`a=Ie{w`|#LK8HMxwu5bh@9|yq)Fr`t5rc##z-D2n@I_=C"
        "b+}!dVUsFlu^(xJix}QibbJ#uyLeGgsh=1@arY6i6*&Kg<t!de*<qF{|hY46Dh2dw8GKhLikprvpK>=tgLgi5_ey^iLLFPSk"
        "D|DFC><Y*KR%vF;8RMe_<O*sw2zju_eJ>!V#oed^qf5bKR1)iFuZ^CAxj9hrZ|Hw|?&szyH>$n8K<x%Ykmy*xu{HAOOKTxnd"
        "Jr;$*bI$uyO}Lvv+jyR|bAaa|l%*nf1W?o*@22OoSFhmYTdSNnMFSN{%zo9nPWSJvO4+m&%F)tds8Q28moa;iBI2e``yvt9e"
        "H4kb=jyg$+Al}+RrXDj61Nijy@j4JrJ-U=_6)>Im=d5og!VzHWwg;KZMm;HvqKw6m4e~+VXHU}(dC0#>prk6<E<=*-+R|2k+"
        "%=07HmRvt|&+xf*7`s)La7(IRE8zylhJ(=bkkPlK$q}ZX=9MwD+90lK!7CN&6$sQGS55hc3))Ye<y@mDwV;v`rl^Uc+T+Y^y"
        "n{D>_xso$4)M~9w@@Z41Z9W~XNr-2j@7&G;6YF#?fN+QgZ~}z#aA%cxsO{nU&Ck=Va@O2{PYRBy#*ZW1g>?4_kZv&F$_rf-N"
        "wOt&(U{=$VLlPmJVmb#cFkmX?&s-9_V6i<1Qve2a%DYb88os*GHU~Fl=AW4i`u99V3+6Y+3ZTQH6-wL_c<X<h=Ye)EPu$=m4"
        ")!yT<&sQ8B8Eq~4b*vp&25sbYiD@0QD?wqm79Q~!4Lsnl!nwS_b(OR)N{l;VqLme}Pp%hG^J2kuI7OPJ+JzaR2Vm~z7rG`mu"
        "E>}8n>C+7N3g6V)l93FfY=_eMYO7SE-m9oOwXsrIODMLv98x0Y8OF1-KwGA1eki<-1ExGwG)ljYPS}iW(4uf+|AhIeX;$fD{"
        "_4I24eochO71d{MYT_wGxp$t1K%Nq-gRTc+0np}B!ZHEdKv88VN-E=20JllU=ccNYMTVnBQJkrfFRz11%Mbc2$^E20pPYG75"
        "~+<^_$@3VX)nN$t)8g3Cw?LGBP$aIkzH=|72w)HlBw9EvPhBF3H+`t5mS@J92OCZk_}A?hXK(fjHfZxFreRh-?5P{Mi>S*Og"
        "%=|$neIS{|cRKhHt;NjyJwr<E2+#M-cQ;l?Jj0H6A}aL}_Q}b-IWtM=xubzKM4p{Q!ft4*bCon%2jwU-}Z>e)~<_ec?s%75o"
        "SP=(pjx0hVEkjqP1Ld7j{F-+B?>{MJpZ-?)v@GDfP|aJ4yneU8AWkWNWj_R(M8#<TM!tie!x$mpk(gcR-sva#t*3MJ{h%!G?"
        "Wg*8Lmxp97cvHKAYF8<B`E^B9Q3hnc+k^HX1;i!*B$>b_EV;2^1j@?08L`W+7y75vvl8tB;I@~hHK+lm)pTN<N;M+??(S#8O"
        "f^6maIi4NO(IICO7A9wBxUqf%)A1BmRl{TBW0*LnA!lQ%xdJm2V`vU-S}M%qDb{=!USPsxWZ8@jD{o<9UPRSOF=!<rtKS`nZ"
        "9!n!(2ET7FchCMS_`q<oka`DP9z^IWkJyRfo<G;0jINt6hTgJL;T0MCa~Dj^|0Xx)>u}#<hj!0OyjyjfkDSbp5`)Yv`h_wXG"
        "1G8<Oy>$*=?}+;yI(hfCZ5wS&T(Ik%GXsREkDc(5sA1p@mdbx8zjWlAKXBG>U>8W3FYSN*GF^CzKlT*;3<Y7M<L5+2|Q`;^("
        "496==g@CfcVM^;~plVytqF|H5DSCH(Vu{+^0=lQoDcaweH5E0a2B;ll-0oqy6VNE@ii0ES7MiBuHhY`4glt3iLoT)vLTHhG>"
        "J3G;F<a`ae=OTEgrrEw~oEuwmAzmR*@pdf?SngRiONAMhyKE&pL&qe_gZextD?5W7HYx%@N=8>eF9FuB+E-GyIfLWEnwoGjA"
        "Yzo~ZieqV<^Slwu$=DW1s|-t~DDX2hA|jc#NMqX6LG%G*@k{iQSiNBjUpHqfU$D8cgdb;UxvX*0WQ!1j+`1Z$Z(_PUm+QreS"
        "{yG0<+EK!igQM3T~Z9136DBHA=dCC%`uyK&*)$o&f)YcEb|$X8tCgfI&p&k<G=ko_~wR<zxvC+h;zfiGqZ<e=T*!~NR${;ZU"
        "%hTIc60rtrCT*%9}QiWWN>|Qv7Jio#q=A@3s<_6p=0Ru4(`g&9$*nQeg6Xm0z2HOm#y|k)PE>mNltGrWrj$ke|V%$?GhIk*&"
        "bNL)R+cbs~KC%{TGl7rqFmw~qhmAO40Ac3*$}OBkO$gJTXvj=vFP=m#-;C&J_Re+$Xk_mFj6tZ#oE2h+zGh5J}d3T$j_pmh5"
        "PC+8T?p9}KR@ou2*rf{4!RBl(idUDN0%6Fe@;xj{43O7l)QAFO}q8<wA_$<!#PxZKth+U>8t5QmJ9qO)@EvJ2xO~&VC5hM>Z"
        "yG6wbYdyGBR$g;7oIDlMuA+0=F`Gz)W#rIwCQ`gMXk0_6XP3!t#BAL3#o?+MYcliivkuuW+pySXxoM+Rc&iB)j2oH72bPP8l"
        "+G$QF3->j0=YhX=oK%3zqjKfy8iQ1azU#lXj~$)I7(y$6Um=>DtVO5$CSt}x#6ksw8T>@iO9NYxE)lSl?pm%)z$J)S*&qPMA"
        "%&+s%>$l#3+}AGac@wAZsCaRg9@ap`og<=dVVU%1pVcf<u>TvURCQEh%Qvki-Qdu@W-i1r8jaTq1sU7L}Qh#p{fwn;A4cfyu"
        "(9S|DAWBb=V04Cm0h0Z#TG;c2|Yt(_qP7q~enF`q4Q_WUVcefb``y$-@vg7IjA`7*)D`6({OBiPmgwlp<VJds{dN>Fu?6(Wb"
        "P>$mCZfcKspV-?2O-#^B!7jBC=&C%%;@9&@E;A{fFzlPE5pJ3z04H&*Jkv^8^;pFHX`4ZULx`S{0TfYp$9>6Ns;F*qW#u^25"
        "8N&oi6^2d1c{9co;x}E^nLqkDk9H)kfa9w+My>Dap5RD|jYu0A);?Vv&GC8)nj<0r7Ui|LjR$oKJDwmKJ;ieJU6lEexUAcL7"
        "cSON)*)7_xw^k%WofV)FNC~Lp^HvrB8=qo6ERAPRCs1YbEz=r_pNVjqHF1}d@7h7@zZ00o~NZ0L5s-(WnQ4`cM)_u(wr0#Ee"
        "wc47?MO0H71(TD#j`dMRh9?cSIo^`c4Jn3pSd~R2qnB!0q&5l5Fl2&|Nhu^m9)Tb0OffuE`3_mJ2y|{5-B>z%n|bx?k2A(kO"
        "$i(d$YzYz{-u4N@AM%fS*6J0dgW&5<6!v8-(BWIVEw;uhD8Cuz1UmJLM9dD{qTtdOrZpHs$LjbD`}4X0|$KS^;b+j_&J{ae5"
        "KAK^dvn|~egW{Fk!NIbcoolLO1y@uT_WoA1bQB7>(;Q0k?O@luO(CwL+JUxR|_hDHblv#xj4kzmK7&<n34z`>C2gfm<9bQNQ"
        "+35z@U0;*pP&Z0EeZIhvtTilHY8;(TV3{s9x46?*IC(b4THlj>ZhAhIkn+u~0bYG&9iDCD2k%b=g*rPN$?FTBn<GP6`&EcAS"
        "En2~-uQq2Yg7nu=jQ9c7k*9X11t_$7%P6A8a)bUO&%4FjD-|&iOOG6U@mvBChANoRZ+`a`jE-<B!TH_{}C~uAk{2t3ZXyonz"
        "9%Zl-h8mITr$dV=&zAlRtbP|2X<oW{jay36Lc+HDcF+PMBb;T41=$(7AYod4vZ~001BWNkl<Zh^EM$8_11J{;XS$`0rJ#NcJ"
        "Y7uLw%6KAXfw@!YiH5bi0>Y?Z<>0ug+s<$CaaiHNLOf8;uUctj`PDsNw4`o=7Y$R5QRDh85=>Dne<xV4LbikiB@@$oT=bcNk"
        "r`s4U`<-t9?{r)>ha3CX&I$Pl%{{8<E!|ez7mB0M&p<2xG^x<3hgWvp3+`s1|aDYGmjc=n^Eo6?~8?51AbdLSwQ#?92fc=h!"
        "v|3?vr;D$={3?>fLl$g7>+HaAZ=iB|D6{~z&5P&BLn)bG4X5XFeDygO@t@4WOGd(FTXwaFGL!m5=P*IP%I1bv@i$U%3+G7@%"
        "rAlC=9;Q-WIizL4i%@X9i1^7QmiJ#th<SnVtp?UYz2#5o5g%PQ}IHITt*98#ZIst(R}*Rj(n~kEoY1eVR?&wGp4KJQ^=c;)6"
        "t+-t(vi+hVf8vITuj_Ik{|_1*6E}(<(tPk!dwTv&IUgJYc4y!Ocxr65W-HJ9SE{4#~z#RayWaD!w?!KeEA6rA5NOy44%yxjN"
        "6}VKkxBA72cvj9^QFz?B7s8ty7JD}N_(nH^eB@1ZIZ1R7vhA&NK@6w@V<n;*#T$@^8Ap9U%}0^%K2W6kJ8OZdtPRYX3=YW56"
        "^lXoz^c!E5d;`Ucw!>ye}I3xZ33j2>9VrOR!MG?wk&*#;hxX3c1DNH#q#c@0cQb8XKk@OQKV$6;jJFp<;hJA8&E-EM%zC>_z"
        "lZ6X8SLD`EkP)Fy=2)aNv0s>vpCK49>^Vhm&__Btg_abUM9(p~-9_OIp-=Z=bT-i&?jZ|xcwSd{P3-o$S=Y1$kn^t)4_>=A*"
        "Yd|Xl*#PnYIhB7Q!9k<D2oCa1#*@qUTH!&m+Vx2&Rm6GNMsuc$;$B6s3Wl+SWccmOU5v=7>n}}=8FsXK^IQ2gCa^%2(J>*i("
        "2?%(~B|sZch*%B208>SLiZT>9KIIT+hXNcL3isu(2_KqZKG=<jL_SNOsSWF;XaE(G$yi^Ia9*y@)8fi3OddH3gq-sy5jGwMM"
        "K_#POTjH0TLMGiM?tR8OY@^zfdjLH@AY^`S8e$Ku!caA`B78{!LArzy_PF68{#B*A;GL@U9wQKy#J;|K~Ba}-JCC{tNfIs;M"
        "2q*UrUBJ~yuS%Yjl5K$QajU!9NKU8G#HqZBR6>WL1t-oM%JzIi*%UAtj2Y<%l{xke<fA=5YJOBB&QE`r#qzLCL6k7vyx;8x8"
        "Ym7=5m5nqi5OIC9ZS;E@=5dDc%0j2dh_@Q)g0@YTTwm8V;P)-$=PRt15#lJ3=7*Dsj22P`Fk6-~YGqMH)Qmyj9gibxhjBGhM"
        "B6<}gaGq-jM_}FvDw9N&4*8W5{({b8losixXe*&xxALR*vpuZ*G$<Iz5DDv6iET6HnH<XT2h!uD6FYd6q1HgHi6?Al8i-Epw"
        "_Ym<lwW&!cZte3I>wDb2<g$r%lQZiz>!a*&5MN1qg^Zuvuss=g0dak=jE;VQY#XtCJ(=K$rWSi*O<_a6ir=b1BBYv5^wWf(c"
        "uzkS~{rE{;%V5mxyM&!0cXygNX+rlA@f!|*vub_5LQ+YTy|cPtYDETOOPSL@s$ABTqdVrE<mkJDl^&h?ST>N2iX`#;YiO-VQ"
        "kW<f^e?2_LoU&K8`Q7SY}lp0Pl8<qAjIpOIK0_0(Y`ErHHc!VNZqSrA{6%IBAeNlp~79)J~o4<sIhasN4{VsmtJHLqe`3G1Y"
        "KE(3m19;UKL&wLh8@JH)H9Q-Kc>Ml8#^WVMvpLHS#Dvmw172?(c5efkzl+Y=5L&Q_+FM6ubr9tmQlo<AbW}l>CJLgKU{*!Iz"
        "VfB|G~(YM&!NcZ%o!A7!)3z2m6gRu(I+)}R2_Zme?>Vpiz#(eUgmmU7GwNZHS%n^NQ$?__K5j~N(H43cA+ZcQhpA--fR;lM+"
        "qE@r4@=e1quers;tW&_AIoD8dXSr*szs1C~q__y3&c$ELJ?t#NR@SGV)B?g;iwjjrdWyJsW_-AahNP6uAi)8Zx6qPOyoKwU)"
        "uDEcjHd$q<jZl%|YV7D<Yp@Zwb7Cn4uLSGk3RXAFZ8Notc8`E(P{C4UglG?_DAG6mWURW(vj9h3Z0<#5x5H@rc{Fx3?XriFA"
        "hfkU!$JW|N9V`2M++wglE2(=VNVaW)us!X`_d!uTvD$(<FX!#1Bo<Yx+2v_@vj^4oh@GT^(LzsGshi{zV){Sk+7%kEWhQ7dT"
        "8jIrf<p(d~@go(=URN2aCcdQ;0D+%kk}NJeVvc7-JzLi3^*b2!hp=n|lj&57HE!rxnPIV<$mT7=4=uwW&~bQjh!=Oe7|qU*R"
        "x|AF?O?t*#4CG!6yX9-_us+Ow}EBp!(YFP7hm~0HupNH;9(W7RHTf?tV9br5lku$NjVVFNAfWZ^-uC3iX^#u!k^*2sv>lVjL"
        "K6YnW-eas|U{2H8>nG6;q_k6C6MMJ=`ADxV5!`i+qB|qYLE840WnYkUOG83QXQ8zT@L`6=TgGC?P?if}~rLI#r6yjNBY<;Ds"
        "A6$oS9V_`SJ5lQ@+?@FdPq&=|F-Fz9qeIKzU7WO!POWJL-q@L;;G6jE8f63!T}E&aSCGDugh=)9KXf3fi%^r@g#d{A;rNvtQ"
        "=v!u9CH<VYHpy%X6vGFNj2OjD)7SuT*4S>&!QNts8)bC+&u|RIJ08{H3H$?H-s)gC65NNJL4O%5Mii(I!EqpJcVeR@LPimv+"
        "Yd5l1)z_-2Tg!#(itNuiWX)+Jm3UsFSVx!{;>p$tZ0NR$IN|x=byWL{6p1FO7^UzdxegVKy<*cu=rGff@gA}H{F<0YrDQ!y<"
        "HH81)G-S~33QJlj_J7-Yw%oKT=-pjbZHEV&!te~eN?d^B)3kAD_!n|$s|T(=8|dY2OeBz%a$s2f;>JEI;fRd)Y)vvsi3^Q`y"
        "%#sUQ)4wC6(|QR$+ui7%6)bS%a1Dr&*Ejc15{S=F0R-W8w+-q&9S%dmXPSf0Al`iOZ2oEPIV4DsatUfkJecsSc%h;;~@Nb3S"
        "vbNhhe_IBeo+4E%YXb{6~`*pf1%!(={jk>K#XH!*(t5XEwY-pvg$g&r^|!?h40f~|*`RTX0Tpz0j8S}J}`?ov+O<SCFz3@AR"
        "-YuFYGEK`b5njhC0Nf<hG*Oo{+Q3<zu8@Cq`I;srlmR_X94%ewnw9jd-pm13$n5!j67d6gKo+Dl@5yv6wB0;!VVtjFm{%{Q&"
        "gDwU`AG^Z<VOZh8?JaC|f%C&3;QYz&0?8P=eGmEU97V8&{bwW0Co7zujxm}nFkdcU22@W{+TFvwR~|^Fn74Kth2bMJJE(0Bm"
        "E}qPVaz#-$p{ZxXDDJcXV~h4sVV(WK%VszIJlXoQj{rNNCiBrl}H7+Uga+~Tp58!xd~i7OxF)WnAeY%O?KTJ^@?+&qG6=|X`"
        "*115~d+U3K>DY8j-A=9F?50SL8k@^FA3#eun$;b&2!!LoJB46k+6P30JEr66FMlJe`QI@;qzRpMr484bLK}@fso@pB*F@Lyi"
        "7s90%0MS)9cojNC$$Fyyy@LnO}hVHu2;i9qHVL+9n7tGZ<F5k8;_hzp!jVM>wJbU$)^1g29zQ%3ohr(JpLs8UUJ@4_W%czrE"
        "lUp;g=?0Al9{v1vnqMSX)<elG#>Dd^#1p*p@mN5!v9XS_1!$ha+K#NOYc>y=CV3+48rpK5rj}S)3Ky-+KHbKXuimrfFhp3_{"
        "=8LgxC@<Z+hl8W%n9e5X_B`zE-NtN6wekdc9wB4)sNccfo{PX=;ppg8Y!JLaxq#<k+FUzTSkgdr#*T6^gGHMHtwMj$kqDeTU"
        "Et*Cku1<Rw>HoZlp3vPrm)=#dutlZzJYum!_!WrP@Jw#5m+&XL5bSvA?R+y@rKac0n*w;nwE&kC1aEdqir}k`H38DbJku+wa"
        "KXaRPh!i5w}IuxOwpgC6dLWEGN4|gX3v%IsA!^usC}M^V7GHqX$#(qF0+(19Js)_ziU;u64L#alqxg8QV+#o(iBRijwAue8Q"
        "gZVbBS%y}pU<pey5@*?cNvetL7!?~8U8w61V18(lj<*YU*fQH^;3+cu@}Gkq7OVM);VJWP<Xa1doA?P?fM&Jm-9JGXC1zqXi"
        "9g$rb}*r-alrh(pI2(RBm#PMSz1ft{mGD)zaz^5!EddV$a`CfTQ<#z)e+d<%Zh|>tVr_wQ`nBpFmF`tq|0-~TLOrjyCit8ad"
        "#IGf%h@4O{n5C(xSTQKRSzCO`H4{R=;_V2k)`&FPuf5(de%jF@Y*krf|LF)zFTq+rz^&UmQiLAwUm#qiQV2;QS<%bQL^Ka^u"
        "w2Th`{ei-+xiB&UV!~4$Ab7UIDE9susEIJ*|U)pYuvOKixuJ`#@)MnI6peWV#OTGK6ZCEu>b4`FW$O?I9cKGlVdf>U>wrf3P"
        "ushy}+XD@bCf#n^Duo(eWI2U-Gbbb5ltEEYS9!9$nt?Y>H)LC;dg&@Qv^MDu(y}8lKE^oLo!<?d1BIkg_8Az7$;85)e)mHK&"
        "X+wrh$z?zI8{2praoDcR5n9Y&IBFDXPUhh+5?PAEsxo<cfVz+@!Pssdk7>LQhfnP3D9cZJ@6o>>>UhFtSG`KjP|9^7Pw<M-Z"
        "z{lQ!Csz^A71e!KB*U{56IOznA%YwK@=(#wf2byqzb=XAtc)wQU-BO^q65%2Dc$s$59J^*lDP^?*G~GeWI;Dx8lvqI7s2jCd"
        "labt_k8D&F>PV`Fnskw?Dk3gP%>m5O`7!R_zYjg%#>Huk(eVM!j-Lx`UlD~^%&@t;2d_88KmPUq6{fd?HE)Q2^6URIhFuHA;"
        "ynyIH8uzLu$WBnXg0^AM^9utHl0pIiRW}Wc=^FSJUu+d!O;kvvkmy&Ep)q^m=KyzQ`laGz@d)~EA$ejo+HiZEv1~Y6o*I2<X"
        "eU1pDaGsHYXgXHqO(6VzB@ragW_5Z)_#^XQkXCTq^#lJ@~ciZ_4+my+N<vs3ZU@^IN3~yZUYtq+1y{jR842XcsPpXeq~jA|z"
        "^Lk;|Bd4+A+>Ka5cQ!~9^xB$AJ1u7bg}rsa{Js{y_nH1C525^v}$(?Bti<O0s`t20p_5tX4OutRm0K>q5p(<iCQQpB`bk)DU"
        "tS~Xrw*{urCjf;m8AMo>LX(bDf+%(rdtKx;Jv9BqC_o_4H!luqT&$WWC)wuE+pRW~fa8apaSn(mW)l;lFCEQ{JYrHS<Q{iwE"
        "ajc<t|L1_g7V=er#cGMdB0p&kt-64t(e3>)rsr?r@c0olEy3Er#&ENPBGU!M*xlKa&oZ0MFk7s^G^_D=g7M^B7Un$h5U$8KY"
        "GOw~B*cg7bYNMzpftSZj8Y2xE*9ZR3Nv0SL>y<E;!Q<PUO=KP<4hQM?KyDmO*}t%iU$ww14W9x?F}qf3(RLTeBre(NW7As70"
        "~YQVX*xItVbt!J`VBh{qN!I_y|ei;4l8Ae;2_pMVDw8c`WQE8GbBOgqqg3Ke0o&iXXb8d7;U*YHSiXnr-YE$XDXO)1!g;fGp"
        "yv(50xuDk3ZwhnOC}jjeu-Y;lUC$qBOQ64g9|?-=mYObXpj<-*fxEx?gdijJrJmNJe6E4rnph?7`~m-QhzfF1(J5$;NuvVbm"
        "Bu~JdBOe1Es@j0F&Vei6oq2V#jTpbI2Q-jL{486uYj&VMj3TKS*MckP9c{zq&>vgf#>!adkMJt=UfZOrlvcSs|$!^qg9ocMx"
        "NC?dwQq>~%VN@Oqz`*mR$YasKLXa->w9%>QiN-OfYvJ~T7o}hn&RSkbVMxo3EKEd*U`v`ng`7=x#=VH&&!$UxewEzNct0?~q"
        "cNs!5i>zDo3UkEm<htx@N<6H+SDE`k1XT7Hnd^e9HVndC}9>{IjCNxzgLZp9l#PUse!QKTh6hj`<RzZs^O@WJl|T-OBO*Hb9"
        "*Z$7c?qgNkUPM`Fcq-+=Nlm7*;h0HH#gtMJBm|I_%0ofI^8Wbh_*lQ6Y-UOBtZ9T%e-blJ_t<b1Yh~kLVkzQB5fUGeb2jA`^"
        ">QA%)0vwm?PWZ^MS|C<Ii3-=(-MMCq#-{A!Jqaoy!4K~ZS9+Ul~GQ9(@Ob|o<5enb+zM8$FiHrXWDFf7{Va9z=aGpUQ1Cl(<"
        "Ve`gT~vj7Y#OFvDO_(wPd5lk*EH<*jv<8wVfM>c+rT}Q*SgMEa{1s+%$f`a#C47W^Sn-Nl~*T`Ad0f*e-67Y%)PPTwuPGOZ3"
        "c+L`Ku@JRr!Y{-CnzaST-G%9{$+J>O^T9fW!VpCf;q_8`dIQijsG?*_OJSy5BlOA=+ZvV2Tfuzq-5=oQ-VPkwK))NH-|b=Hd"
        "FXcfsOk)l9>0$-y!JW<>qET%gD0^4BYgR*-^Td-6yt*_I@T%feC2`g%d||xAAbKmyz}<HEc(P_>Bzf%qsHEi4S9$!##2m2=d"
        "jEUwsvlE1w<IeQpt+9Uco4lb?FoY+Sa|xCH8Y%x}Vy?E<!oEv#?U`>J_;G!Zv6MvZg9-1CEv0ue~6S_}uV<DV|tsZJ|D`8eQ"
        "_XW&h3xMj>&kd!bPy5jrZ9YGipOP__{2o6vamGHR#dNKd*cqKzy*#6#?}N&O#P^xDNuey3j%6@h}zH7Feyj^-hj2b;=6!%!q"
        "hIy$$Rc!HAEvOqKAtuj*>2Fb$->@0%0NKmu0i%Qso4b=Vsk#8d@*|D&bQSmK>&EkornKCsd3dKJ&l8fjc3Cx!#vQ@)0FuTn9"
        "r5L-8kg0P^B~e?DwQ_1MLOM5W=J3@OoO+3Fb%Zo|AAQ|IP%h97$4Hk2mQRkbI0lBegRR%^z~NYn{I_I*Dmz6v`v6mChG_H#C"
        "gBH&auRnn7^@EAm5nObQKSYA!bpsnc}>Hl#=rWPe~6qm46cVL%y4ozMV^`P+(53uGF&1G#oz=-N5}BJj@Xs(-1mAtm@Eb=Wz"
        "0zXnq(Ei^IUZN4t&?a<HP5&s1Mir==e7Lpd+>k!o{jgq=hEGB&(1cPHn+tnt<*|R^zR`O^oIRri)N4FW!CYd)T-!!ERB(-@F"
        "6M8o<>}DFR4AVyFE19&FW(UP;f@pIQ-(L~DrxPi0)v(3K-Qi{b)SWgH(hF)t=lD~b?#v_LvP!eaCU8v_&Z{2T?RzpD~u$e1E"
        "k09R!pwidQ)3fFZtnIZ6~+T>U+6VqfNucxVyvw5Ba+YxS7Tr82X*l}#JKp;Y<OqZ!zq$15x<F95>Z%28`tExnpFlvd@hfpG|"
        "_^=THqT@fKk~Y_e5{tB)&tz<A2fol3h+>dxKpxuSB1AmR1?{mNADUw!C%3N1VL9AXU7U`_@-s7Ac?%L*Xx9XC12?wU5r<0|v"
        "+^Esx*q4g;_#oYVj*#J9G5T~w<utiG`Owh*~;m6*a&=DgV(n3`sljT7H6%oG>bRkrqTHHGma~Vd3txn=qxMTe)(nm&cW|Wn!"
        "v^Bg@nA*y5iRG7GCjok<1oy9<3L*@jH*+z_&K;<E{A##-j_QCKC&k@7wfziE=U%GgP`|%0N%Z-8AT`aCkC89J58TQ7m&@JRe"
        "I@cX~cTR?!^SgjWK;xH-Vl!66>UHI}>FcWZ3j*p^Y_bWHzF<!5$wHWt;b2)87urdir#{jE?-mqF886N{|Ico9j=lc+<5pGef"
        "U5+1HJWK}Lro8mOn1ChEzr7Dz>rR-^qUmuw<Vqc^3gJlWT3zSwVykF813cf~8E-mjvWo2R89<0)UMI?&rXPpXX(y1a?<dHHq"
        ">SNTNKk7lzR|K!ygO-)ZING%eY?#bsPUr+j9V}+c8H#8DH+A9X^n~jpFHDsAN{UCW|5RE!MG8L+;in^b*%93G6jm}qS<PT&E"
        "10>780#o?-Ul<}_8Rm-M+6#%=_&72aIGXggZq=>cB?i~A!EwBfC^NecT2czsQF77j+<}(;Tz}$K8m!!&gK^G-Mf!_FW$w@<{"
        "F+KJ`o7?`1v6$+rfYFpZ$k8Ia}g;-+u=;*0vFJ19V&mXXl6b=l}HkC{xaqhxo?N{(|CAAjNoch-aq{@%Z6;n1?HY1Gff!Z1g"
        "(V=(spJeTr~&ihMpn5zY};9oW4+c<VGbb)<UFS#?sRdd<OIfWbfE3QY+3G_(~f3N8#RtXPaS)v}mjURG7AFp?20O>@+^jBqh"
        "Gc~y`p1*LdlHBhc1`HNea5D)nf%R?iD6uUO1662S%K`ydd9$Jx6H;0TTNy4PJ7`-UOpQ#}n{up7cS7QQY1S!OL!u^s%sd6&}"
        "4I~j2D!^8Hg+_e9MO`G)!XrtcQBrP(@bwsev4FFh!<o)dE>k>w>s@T#e}L}GUw}JU7j6fUTe~1~rXkdHWQ3e4y_Q9wiH@mi>"
        "0qe>Qw?A<%NOpDl8~z@zv3pUex{K&iv>wTz-+#k#8Zk(Y>p|p5m%)uz>0I!;Q`FtLcIu~%}!8G3ap%coFT$*zk7k7|7#AmAA"
        "A98o{cpx6}SA+=?55P2UyJChNUMkd>wI=<MiMd%V`3;3gFvA+`D@V=jSY*a=3wy58i)-ul(#Q7;d`Q-#>t91jrd<L++*c!X;"
        "w<+U=7RywSwcDCs{pR0%y3!(a*75f!YUn{fuy3#6dv2J|$maWS6b#*Ldu3j?ox@ymj)QKZn{(nO(lV|#$t9();x&!1wnC@@*"
        "50B5^nq0%SF>j>|>^A2vTa%grRyKW!mumi_-k(21pitO`MW7m#`2XhIFD7$`nv>G|SsP+V@P=V9TFchAnWx(SIha)+1x8fCw"
        "aE3gb;)K>DVTPeLL|}KI$3U4RRKp`MT_jX_6)ci~)nbK>-GNeGX-YstjuKH1hFpvP5`(joNbW9<Y!eYUkjPI&m}4JXMttOSu"
        "}G65ij4=UOKE~dyuzx^vB(n47b_VtvYF-$&7Z+B6a_7`w;>uy&$0Ejp76`&^EvWzF2=Czi}>88RDtH?d0N7ur12>o)J?aLXU"
        "Zxe@oIUJL30b3w6fsX)N<k4Hdf(6ngE)`(zCF`M31fqH|PjyKA}|#Q4xl$mwZoDr;%%<)PA&lXocS5O?J)XRq~Tt2mj^}A;z"
        "^a=9T&IryuQlMZwDV|DS(`Z*2Z$EG9KlUB}sIC5<1EDmT{g>|g&jrsI*km%G34Ep!YIlOH@naMQ=LRU{T6+(3D~qh-t_B@yM"
        "cWE!Gp+%xqw!-T0cwE>42u$7MJJQP92N>Cz>k4+eLjITLe1gA@!)HdcfIGWAicPz{%%&uL*c8Q8v;y<=ru#hXH=xXwb1bY!b"
        "Fj|4q?u4Fi1+a*6u>_G~t!StL4dI+Z4+;#bB0|ZAzS(0GIz}b?HSD@IRTj>&YF?E!PzB56&rrT`MNZ^BMT`ip;mUR17_14}N"
        "AV6V)u=`>jY6)Q;<A4j)Be$pN|4RIV@Nz{7B1j+Q>@zt7Dk0CiQ#x_NaGB37Q;wZ@Y5P@I)RxbC~F(O-9x2ia7!IdS;D4Bpy"
        "00rdKsch#?bUBJlUtndCL%H3q;u&!pg(Cbzjz7x<eRN51QUZS$oJ!=K1m(QBlmTko&O`WI*G!AZ>`kI)#$8<33~Sp7FQoUFC"
        "Zo5{^K!QWoSW3^AL{aWOi_-rfyCV8{tLJ3Gg8JXUrFT87Qt4h#}Y3j?R8E999A+v>rxU5VkD&Q4*P6&#xcJPmOa30knZwuK2"
        "30Ky}z#?PcU>rw?(7wGY(FEV(vQfMW#O<YE+scOw2$r1XK99<S%P)S-QGFIEDE2>p_A!wYZNv9wPQk4m!V;QA{a<eF_QdaRL"
        "JcFo9jG9m>67+q*H%S~^qD(_UDyR;d&ZZa)hSH7tzJ-Ki2d$L+wAplqDCBOT3NOo0fx(31b&W7HA51QIN^&d?*@9&K_*Jd2`"
        "HEb^hE0pgA}*lZ1o@hTuq`1Q3mQkR2)|ZB<;BrP76aRe;aU-VeFZlep}V-i+G>K~e1>kgM0k9JJe*@5&9S?;C2=Cl*#(S}{$"
        "D^$nB1g~Qy+^Zy^&1x2J4`k0Sys3&Jiyv%Tzo!@jBvoLb;8LDWxbtMW))IV~WHtW}#GDak<iR(Cw*%6n;q*ZwWs<#vptOW3r"
        "D8SBG0<IC%dNR<jUJFa%6bI@MqJOTUDiP`N|%pD~i<2`-L5z<7L$)HL7?ck$$Kf=c6qJwUAm*xbB}gTpbt_A}oRIsVb{sT3E"
        "?hupcbEycxRk-&G>u$VEvM#F5j5QSF|bZ~Y~6q-pF3ZWz##-fbRk&@2WvY~PqAz7q?Sfuhjbd=}$aJ??R{I#FMJWSDD-$rS8"
        "cz^#C-}v^wjf+`=!R9UO+<Xa!w~fa~EA+QsMpXHD@Y*+UK8fJ?YjFI&bfMq-gE#TBKmQ$=F3%$4gE*R_!G^M~`LPbMhG7%Xz"
        "JQPe<#}s>WwnS(^P;$x%3++{KMRdY3XE_bV&M3&@&r9Cff1eH?8$erH!yK?y^p@_Bb@`Yvn7hCMBsTs2zMP<;-#W6g=M+O$R"
        "V<+)FN43$KxkYq}Un`*RZp-1>dLBIz>0i(t`0xMXg~ponaA%5<|2MLn*K=dTcdjudeUQYmVnLEYn27x}!Y9Y!!)`kDo<+!VD"
        "c->uY%7#tsI(j*yW(icV6FU>8`d7D6iL2Hx+lVPk6pzURYpJrUu=s|fLuWAGelm>`_3#1Ac@DQ%j=)(lvJ^s<rEVVU$7OGG{"
        "C1%cS>&`yDoP4q4lbW%5j2W6W?*NC7fo~LVB==Qo2MLD8*001BWNkl<ZjVC5Pm7+bgBgvMAaUGFYIlC0eD83nmL~Z77>o?ZY"
        "HCpmNi^S`%MU<|;bpyM%?qIjGgTAqb8=W2O4R&y|zlq7ir?N-!`(L>KGPZVaV*dCUZod8ngmnfjUgE9+>}drCT7gbdahi|J<"
        "<x;fD#fJ@${IHS>}VR?B!_PVcyRj_%)*5roa7n$Re}3@hTCxl1TSFR+rW_(3LV4i(6g(MkZ@*tI<}A1lHQ6`qbgdivW!vr#G"
        "d8itJ`0|&EXz8H@=QDeMgEc-s5bNStRl?5QRQXnt9%7-cBXDzyOUEk}QWxB*p(iux2^F!1|zr#l<-s0?T!Qz~Sc&k>_XVuz1"
        "fySXB<+(h(3%)eS7CQz7;{u7hr`2is>OM*lM+MBE=7L3gjCp>6SeU19sF2jjQ07(s_|U>S<>Dc<{yUxzW?M|J*8Or0qrV&j8"
        "6!o}eu+}T+}R>a6O16#N6V^P`g+#bsL0zKOi+CsEiV7M`W;TT96UZv5ijf#H*u1!Cd2t_nTl}z#Yo$uk+Mu6KJJxq_EVIy#%"
        "<*|%{xp$isxD+8Qy@X|RDi*;sa+p?yI-O$6kD#Z|P$vhl>r)tae`ft}^Q0}OOH3zo%qA<0E~Yp?A7eD0;^E`R=nsZ+1Ds!6;"
        "K`$>@^Ei$ZlT-var@p)<b>Q)rqp+k#s)4f=9n)?hAeP!_(+rruFG!R6=`@9#+Z-hh?iqH`U19=!6<Xod4i3>0JfoHIa|uul&"
        "z@9Wl2C3X{yYf<QgfGp)9pO)_VSVkE(fJs+(YkNy#fosgkiQH-DBaVG^P>3;CRSnLw{1I7W%CQv>k`Jv)VCFeo@eJb#XSbt0"
        "R#qsOpK8isNar&kpp<O*TRaYrHMr+FMplnSq*B0O;{LjyvUD<&I~bU56U8va6)mw0vNe!Lx#<%?@GMoG=g>5ar<kIG7#Hj*T"
        "+Abb{X^xldjI)&MQqFgZ;N<4*AjS<8Xti@C8W=m`&E4Yg>s_6(%KX@1C=f^lZJA~_*7<4JUFVXk;Kx<g0%6OI0KU~OoFO(F9"
        "#LAO~-HCLpRAP!H2l-|M<dv3^U81^Xh8m}er;YOVVWq%D$<}hXOr7Abf`#K0W;lT#p1>YI##$MpYnfP_U5LD%oUg%fDBe=K>"
        ")`JFJ8)c%YGSN)9rRoijs~o)-@uKRzJ^I;<NJTG57QptXMW~e`1;TOIlO%T6)B>I>jP13u5S%7+*reSdX6ZKadvTm=g&{Ev3"
        "?7-Nz}rXO@sv-$C0EA@b89X)S56YL&j|L#a!Y{NVeu@r?WcG0}%^yY{>tKlT;kOH@CKN`|drA=OJuT7&I48pP%97*MA1Px9;"
        "KoD__AftdN!--hBTEFWmbwZoTvs?A>`4wb8*UF7d*h`&irB6|v5P*S;u@@Vx5e1`08|Z0((Yj6+b)#_aM#CPwOC+ts11)2<R"
        "#Tj*H%lnnx(p}rWfa}Q5(`tW;5$4^kq&yh?fC?k&AJor`zz0Lr=P9XlnEI2g7!!k^SI4x*|Nz>&Fi`5E~<y=PQzVE@I8jA|b"
        "G!pdK?-EVw;^=%N?)`M`*Gv;(79*x-8h!Yv@*~%WT%9x%hyE~2r8twKwlRK|gGEYRqU(F;2R>}_k&+l^CyaEWx{lNU`UP6B9"
        "A-GGOk$ZlwLBpyvK;u9CrD|}?<z|Jh9DAACF<N1@Ra_u!J?|0qgQg_#7|5};G_%G;&sS1!1F!1zr=$rQABl)j3o!r;<~OP*D"
        "k@$CbyFJuR>C;@)TRuq@)3em5V|<Kl-aZL_M5kQmFBe5oVI3%cz5sIrOs?x={^3%8{Lp@a*9uwYO**Y>wQb1pDv4hoKRmGw7"
        "oej`3@|Yxt%E+^1#F=>ns(3DUK$jO0W^R8|<mz%P4!d{wuBqbdBAiJf2_$2z%46eH=l<yiRZgAIKDyKkeq{bdXvyo?Vno(eI"
        "1zM3OTI4$8sKokC`d{#rGDKI&TY^3-U^1Qfn2Y>Z%{9W|F@GCgh_As8)lWwIfUL>DX*~>^aE2%3i!8Ez7lI_Vo!XQ75%`1(Y"
        "L0`QbWi*wfimqK@*wqo3q?JU-qYH%7C)fy9=xR&&bpo$Wp(hI&4_X>I;g;|f#c-8w0^AhYxVs)I+ZS%6&`dt#(f>@IAmKWL)"
        ";cb-#S+u~_weYq{xP!SM{tWJhTQ<mq(GL&=({u-DR5)6$Hx>oQzi@xvzREY1E=9Bo3@9DjYPMHi#Ue2wS`HXAR^jr>X?qs@a"
        "*wh(9=2Y-(JV=#u|18T|9mFEgU}m0LgrcDvL1ebr84~wzm4n*v%CyXcc3#cuhlu^K*3cCGzvPP)$ETwLE~H9K-zLYp-HDU0^"
        ";Ak;FtX7!#3*%7-~vw{Jgy9}I<aFq^NW<JjH3h1)N@AWpxdaReAWXl8-Y><FW2h;A^T=Q<8gCwTegm+_@9-9@kOAWi5ZUE|5"
        "4BRqcp0J>fvUKZHe?1_n}n`Q9!?qIdN!12=w3f;xvc2_phcDy99sxm}Z#CRdi{fQkM6|x9ZJO&c>I8bEKBu2Jc2H)iro4!U2"
        "-Boa9O=4@7167Eg8Kamluv(6B>&6arX9ma81va;H4~7;Xni`lV8r;E67<z^q<Q$An5ifHBiOTr1Sy*|9=s^}WRfKTWl@aH)@"
        "#JOT^Q9%-k9VjAkt0wca4DV`M=nhso+wF}96)$EuEn|`C**E);QCxx=5V4@bZ0ZHhat8o>0i!qa(IAeM~8@)r(#J^&vl&q&c"
        "DFPyKi7b^mKa@b$=H>_wW42cs@!|&nHrl+3a!*L-GI_o08EZiPwUXazTse5-%G3ri<p*t!zsaO4j<mE4~=7nOP;U%Mfn4gq="
        "=d#Zwr|Da_?Lg2IGVcsSWV$Jy~2Ha3R1al41a)^Qx42<rF${onsRB6|(<0{Hr$`}4SY`!>3r`|u493k3M;*M9}~?*0|@{Q{m"
        "oM;Xx{%)nQ^@e-yN7wBvP8+&YuNaVgH3vd)U$WtBfy!{Za>5E{4i!R4jye6GqAfGGC6F5{pkwaBbVM`85g}g|yTrv%S%@jLj"
        "7S|5U;Q-4h#M#*io}V1!&G+9!&|AYV+}Oj{f9~th{XTkY8&ZV4^Y9sZ9y{MPROS#?cMnEz1M}3y?!7Og_BPRBQEF<4YFiXoM"
        "M`3FDGN3i>c)or^B?WK-Iz5iRqS;ob7S0ix%{hfb+L*u==jJcW4KN!ir0%L@4=2&NaqXqz75;(;dT13d|Rp6$`oP3yx#<-r6"
        "c3LpO*;M1~?m!By^g7VV>_JPGceC+dWSN6JZp}+AxmhYJ6k)@EP<RxQNRf@uCuH$D+u^6nm}PN2;6-u*_2=w6qY9JyUWh=L|"
        "iR1}twlj-?oZ=1GZ^Zu~^ASvXi!`6{0!K`F>LE$E@Ba%@>dn6(L?=pjkUY)%Xvvv>}h4R=DqJ{xBZzC`AfQn)+f6`9Fv>b3*"
        "RQ7E$rCfKM^P3d@I&YMeqWe(49#N&?z8j+UP;-^KjTAtYT;;Z#2Q*lf*eg5z^-hNM8OtnRvGX7PCSj#s%J3N$MJi?XoiM#$Y"
        "+t+yh_%Tio4&-M)eDh6odtVZdzg}U$MT$6MnuCr`Rbj4sDi6BSkQ)`ev_z0_8k8fT`Rm0L508Em)?au4-*m*Bd5}aBag-Vz%"
        "%2{^>A2`1KxPyOGZrun7qX_(n>!s-F4Ue!9wb@CR%M7=eLzFoNr?}}E5xj_%1k&c<Tq0^B1%4K&dIQmE2Jhl6%j->)j6~(7g"
        "3d7CD7@^2Z}pVm}Z9L;sfzSBQ2z7Iq2Q&!r|VxI)IiX&`b}t-9chFSR^`<JVfmbr9tPYor6qUAHwaf!6359QFunn8~!YHjjk"
        "Vm6v2jY&n!-13Utj1wQb-jlO1v*%#JjFgJD;4dvD&nfsMcxb9$rei&6Kum|~lPoP2`+pSU;uvF$vs{MH`M9?m@1eCLUm6iJb"
        "yNXfF)lG1Hki8~35PJ%WN1PKrzAM+pRKM0U~2+$t_1PPqLXeXWS1g*B)vRfl1>XMhd^HlS2=6TP<3D&dgP-VvLxNRhTfMW4h"
        ")va4~&ff3)yw9`NZ!PUQx=x5?p@dn!j-=Q?FUVo6#jrM;SWaG`d-O4)p^tJYkF9bJ`DGskL&fCy33@LMP_J*oNQXFnc8I4B?"
        "!k>!eDm*pPtY`#QVCOMD&{Faba3+YKD=Cr{Ny?E%ei#%XvWcbfwRa;0=AQVENEG#%Y=)>(n7IV#%M~t!ca5_Y!l~9Q`}0-Og"
        "lI{gPyZ6n<V0>+uW(3Qe;)=qSNW&&KqCC=A|~4iH~}{3DYRx<Y*)(qqp9E8{_E#v^+a1w)8HB;}HVTamUftdFShVlq4^}xi;"
        "kADxv@Ukr9ovg+T&{2}YFSE0Bws0qS{U3EvqZ4fv!hD4LAK@Pzl|IDJ^f1m3I*XVeEuSA|Q&*dfL3BBzv)u=AJ@zGou!mzd3"
        "m*uMD|wB=l!Z%WFslO@ni2|#AYO3NXP6L<kxHRsuhvdYL$`gxdZCVu|gB^_{tAS7nfhGA1UoR`xvM-~ht=6J?1Efg$6f^cIu"
        "l2&pWP>dX)XpCXGU6dwcRJ;IHGLRNyIO9`vdV83A4s@%Ge5_*GJ;C&NAH%>!{l+EO8xE$A@4?b*Xl!gEqy~oi5{i})Af~&C@"
        "g)47Nh+EVj&;NlB=Htxz=>kwyco-j79z-#g)bAKs?h>!FoF^cp?d=u-WaAkhULu#f1t#=U|u{g!P?d(<SPaAXERw?H8a9bKK"
        "Wxz(;_CzJic_}HmqxRkSjFcqy^-XGSsvP9WJ~@2W~in5)M(M>#@AV{>%OI=aCU6StOKjl|)2Jhf!8cGMm!2O=*JCooQG($+N"
        "828|Q|KoP1uFQ5d9)HXTi1<cn}!2MbCC%0*P`6;zw#RYfAi-nx86sP4V9LwxwtA7cNwgTuqUOa!i)s8!dnb@@83-?)WRt%0!"
        "<AeaOw*Xn5R+!U8Kfurrs>rfeN9(%$j;`lra2!{QuMcIGVBg+Z>tG?nd>dG$qmgO)<HzNy~IXQBDM6)r%-U}(Tm-7j%L_@2v"
        "CZjg;rs6P>XfKe*6?5#W$YHibrkiET<~rc|wPYefjC_$}JXJJR%bX@?g>mEvhJx2$>_oWKEQ@}Zn~D<$SR^4F#Byk%^Nx`2;"
        "5?ttVGbmb7(pV15f4EO3uhK7g+t_n@i54~mrM?p3D#N-d4f1)kV1?Gz>tQ6Sk`b3=LIPt9jYwNg69)<P$e?QPqB=a@}Bq(lc"
        "t#xxq;kt6Y9DpeS)Jd4j+9w>Ieem{Y4j>qQHwnF$&N`p-@w|jD$%^y%oDx{Q8TG!;1yd%Ah0%y$kNj)ku<$FBVi6H}h5DwnA"
        "yF+~BLnN~gBcuB}F-tDk43VUyzUWCG3BVZZY}(!*aOn)L-Iv{75bT7FXwN<NFQVgX;ewvL_Q3plfpD1#%$2x&ULvhf=Bo<7G"
        ";RmY{MgQLSUc`Z1WoE)6u8+YHr){U$9!TlfO#pnQv%F#ZL+ZlZzN2eb_uY@-T3I3fA{w~~P3)gqHq{wO-38sv;%7$$j!b8<y"
        "u_H>aL9B{XmY`<Z&3V|M+<}Kr6&`Xa$7~B2%Q<r=P%vW@Xoxk)KwOAR_~`fv#&Z?nxR0;j+=TCqkR}F#gvOOBn$-sSt`9d2q"
        "2x?VV+Wo;6EhO^V~SEecmIcfIXwNZ`4F#X&XBHhgIy^tMb)62oE*gz6NhUeUFLJiedQRE-T5#KpxF+hv4d*O#%Q<;r94OCEu"
        "oYx_^d><Hq`1GhQ5P#sRAuh5b0eMYYSYft)qfIX2U+l!zs?X9*X%I{8<l2$H#c^{1El^t9bt#--hC!p=4DhdF2;B`g5dej9R"
        "UV@#!I|TP>9A5=@xq*P#ZTxntt!F;uwz9OJPEBbR|8(|}Hmflz+Q+VV-ACS%2qFrLh%!20aoV~j^WD&-1p-?|G`G4c5EQw+~"
        "KG#uimAO0La_>-}O8^80`+t}RP#4kU2B%<QG?|uMx`38E!9!iD*&k1oda$uKA*t~WNtxMN1S?UrD$^}J`bmu4E49d#u^xtNO"
        "EE6|o9!LsmS@C<&$S+yW<$X#9n?FNt8K9(TuzVnJ=dhhA^w2@n8>4Kds8tgf{t3Frdr0G~$SD^uV>Az7<SHoX4Rp?4;h-0xQ"
        "f(nmeOSqWnvmtAixz{Y)|{CW;HMiTGJ@jsCS64t_pSt#=cmgr250{b9@Gj_o5gM_IWWvZ<l;>CPLMN%ZO7OSi!}d4L!k0iOp"
        "sgBUc5jl7@@itqZZ6iCvHJm!sS9jzKj7RdMe^@FW{mD)N>|^wvHO<=Cc8Q@<0A}c<n3S#GUeY;6cYAV7s{rgCV#fIW=_uWFr"
        "kaydvg#if)NhenwZE>y9{Tm7JDrmzRzsh5URi!Z~!8#aLH1?s7OqA(}~xK5;_WriF5?jb+Y6E^msqhjC9=+D$aW0MF6|ibf9"
        "Yd>uuVV}Jm0p@F4ZKrxp`yl@cA#?Uc>sVs!p-#O}FHavoDgowQboJEY$nD?FvKU9RWJsHknXa#XtQa6^%@j4)BUy&k+^ncp)"
        "P1BI#fI5r0>wP{7Di#ak0L&L{6gfgG+R${4ynWb~f>Omsxsc-8wFZtmeOSvGUcXvLr$5BO-UH}48_DKX>GW1>>vEFj7|zxT7"
        ")~6dI=em^v@{2^)I>n{k?f#$W&p`rw||4H?k_$Brg<T(Jv)5-MZQrMktP4Q{Fj&q>Q!5&fw+5!Vm!qB^fA)j9%`wBQGb9+tp"
        "?R)F+-s>5fv=P2x(QM>y<-M4q7_(Q<{c_AIL$(EaoLQkPz4PolOyfGiS2TfMv$wthZ3Dm0^S$+~XM>X90)KN#?ZbOX#%%3YD"
        "r9A(P=$x|s$6pUiQj_}^tw9?Lx+hrS##th|MMPD6pA(xwhmCl<z*ZW=dyFAU*FL?bA2aA7eSGmn+AT{OB7dZ|$dnv+BahK92"
        "kqM1a(%7Ykjv=rzmvm13K2UE3>a-7RTi#kPi-DnWuwBN`{x0>siKj&m5gjFhtaUqyca*@C`^YB7nbY>SR{TIiV7d2%UyJG*k"
        "5#{Q!D$;0VS$)5iPVM6NXZQH8dR#OW^q;+yzxzK23jV>H8!(qcNj%{tb^PJSpX=Dzq2B)b`!F_XY?z!INeDx=aqkcRPdJM?z"
        "WKfPv7OWKtC0gQNRiio<7dxtc6fr|%`qzVk^p0A2Bv|4(--FXDv<`2QxTJCB)s($%*G2~yAIp!qeAqE@52fr6xl(`+sIKWWS"
        "8XhO`W3SFwi7(#?$3Y)RLCCvS*nXA+OF+(C4t#IczNwJ{sAO!(kt_^>rMMp2@WsJ9CT=CQ##8uGhufhw7G4-b^LUGj9}Ngw*"
        "aDaF=<}QmITOKn*#Ii48WA@M7q8HY)z>J|yml#VN0$V1Z;lL^PctNCKz@9kFi0k9?U7@SGi_OLQ3`Zziba=?0DAFHYgkPoPI"
        "l7`Z&)r%*iwv;G2_)k4`Q!Jm34#${aIc?ZVSz;tjQuFpL_hkU7q{=-LTZ<g`V$M;ZZv~lHf3x#SPx-x|lcQNi9<Mi|x)00od"
        "OyN5wFdku9wP9WUCYDN3)<sGXbYA3q!niL{1`#k$fo*Ln|5F`?UBz(Jk)Am_XEs5grX`kZ=G3L`5(PbnvXzIDL<m#r#Zr{pd"
        "C^XAfimo}I0IkocQAERtnFM!qtTG|X2fWf#6-EhCTt&X?*x%nM5yI4@e+i26EPzVD1SfCy<1t_W$*m!zIy*3JTfm{rbW`()q"
        "{iFatbw_Kqtq9ys3B!TlY}VQxQEng8}Blp|~q+q-_@z7z{qf64Svk3aJN8OHi#=VJ>~lLl-B9Jw)aNM}ruV)<)5wJEVrG6Tv"
        "!XAbD;8C-6jMPo#!~^d=ruo#TP5Q}DTCQyh?4T*lw_!Hy{xDK6qM@eC130@QsF#bBV2tD!*66yq&o1v#66;VSZmhWb)Ld%8d"
        "~@=;V1Sj&u$G<8PsLPu=%UhG1%4XCz)RHJ$}LSebYmd~^S5BsOPSbV1AnLoiyF<@_A#?^P;hgB+JmPBwRih$H<_AeFb5C}tz"
        "iXwJr&U4H%QZotSSssK0l5??20^}kOM!0|#%utNxD900&lLbt6)GSiysqIjq7zLzyL84itBj5vh($?7}<aj8z#QvjC(erZH`"
        "SN$s*lxg^^ia*G*uGYTnwH?rmKb)Xm<&$g&j%=)wg5$`$M9T6{Q#5MTnr>uzKrf+4@o7FqAX4Vq4D#e!i{Ksy^X<OfJ!CHK^"
        "%{#n0Gq@uH@I3Yh{>h`BNyKhN4Z>iE~&o|1N^&EOG0`I*Mk5sudt_`nY;+2U`sTEjxx?stWyk+<A<ke~jbKF}Ck~6`R-A;YL"
        "d=q6kL5Eb$@?(_Z*=0_H?NL`()_y_V765)AwQ>Jt8f`*Ky53D|duA|m)>j>S*moIZg*I)drVpez<BRNF}BF_%F}jF9JrV_<f"
        "t0z&#@6zVl`Q7$}Rx{mBnGslyorEaH(^~*crmgJ$ptmI+jt0=c?u!?zT{t~5m)`g;5EHM<6$|h1Phg_kM<<v6Ro2H>4M#>Wj"
        "S<mc9MRc{%B%`5PE}&enVe=42`acUaYO~b56gqwo$#vm`OW|hmfJ;|r$WC66fr8mlpe~NOLf*?X4AE^#JtQ5JEXG(k@%iRqI"
        ">~YLuV-irQv-6Dvzjsqeoi%1(Wr5Mq27%he5+{5YDv@ze|C!-YDC9ic3@heJyylk>SL=vfAR6fuUm~gzsM=OxXE86{R=|m96"
        "GyttiE<tv|aq3tB;-a`p}y1!<?R?Vhs=(7PjxchbNC8<LopWh4$Hfe)nA%^AU=<C2n2XLdQ2`WB$!=eG6ZC`x>77=m+rC9JX"
        "%XL|kehez`09wr8I`#+C1UfVJ`(#%>>m7>`nf+7g@PHVRf5&jzn#^*(;~2(xa8hqGfS`5LB?3QxC@Z|$Jc-hoxfLCf2+hO!X"
        "%3C<R$J~@$GlV`}K0dknbR%R$^GgR~`%GwNh%|S62!I|_Vo@mfNM5_B}n-QjrSKMC5Pyh7Ku-0tgEAM|5)shJ>^5IVoF&<5j"
        "ueDLO$|w=ZqcI+gUC{taJck(<0KJX=(nhFc?7n}~2c<b~oXYx02YZrJQ04^6RpsMEZg3<XrGbEI2|rGl#Gz=gYz@u4j#1#DX"
        "7b=ZglR6&8}(oZI*wm(O<zN+eHUBJZM2JJr1L2z;~37Eno_`0SPaiF^&((AM`sY?N<GEvZ`{UszQDbYeu(!zcpqoSN9dfL;L"
        "dg%H?Lm7Y&^s)AH!e-Sz!yIwI%l{uP?1}MgRVwKSHlR!+ah{)|pRq0&m_hhFQpCGRp#VN!)F=Tey7rs@$}J7hu|(qE@IN4Fa"
        "5=9wP8&Xtryx^9Bavp`3{7%{5rX8hRtzMHAe4<4vq>U&bdd_YjrWkrZ2~v^J&qGYWNtOAFm;gh($zD{mlF3lccaf=nis=UH2"
        "saCaqG|Ns9XoiTP^L;%TfXtsIB(2^naq=#J6L)BP73%gLfGbkPr3H<*d3W|rarJ|fKi*PpeTs-~sQxxdB(=^nIWpq#a81|=l"
        "{CE$g@)n{vk79Kj&DJ$2T1if;EE+U+lTyZG%-}4hGFG9JC-cj&*2rQ_R&Vk+Zwy^X&ipriWE~DJ!psX~EEX63>{PwdDp}00l"
        "be9g6J1|R*f~WI0~E-v_x7+E%*AcWB!P)H!O)pv;<)gV6utQzdO6c%X_g^ffJ?<PzP^1GciZb2^^W1qhUlH_VSoR*z;Vm<8W"
        "baklrB$l(Fm8Nl2fR{T>L2}r71u~BxgB}FVD4hZ10JqJCboFDfwD3fgOxch{mXdW0b=Q^5Fy;J7-oZH2&UnjuABoS_yW(1#M"
        "{{oU$uwVtCdCJJGGp9UKfN=m#<EjV<KzOH|Abrrlqlcl04f-TP4d6XZ2tTuThN_NK0ktJT!Tu)jc(7#I#`vaqsiA>$(2wG9K"
        "V=OBnYF#$xhZs$}XR9luQ0$z@nXY&OX3rBQh?5J&SZ(-riF`NvL#2zX&8<)1%aOH9vS1zq#d%cd(8;gmeULx**ls%HH7tm4{"
        "^=b~Lso?NvPc(l4uVqC?vD!qUQa6_89>bOiBDPKxOHeT}fruJgpqW1OZ~j<8l~*Ct7aW%Y2|mBrzu?3aXBx+qy(1X2V|blMh"
        "zGBrO-~RF`zWLaYE~@+KB@|$rH3$KM3F0+7>*z3P5|9DF`CcC(K}l>a+qbdBwfA4MU*NPDMmTAEY!=eYX#XjrrrY6@dQn+Bz"
        "OtEWW#P&pmMxv8SoYA1zm|pVqwPaCSPv}awg-5OtmCI-p--js$-+wMA2q=eb(_{cURskD!hP^L0OI=hm@2Ud0`BPMOxrx-Lo"
        ")4#A1qvD`GeZh$WUp;fRN#_@(?#?6yjHw4zEu#>`4SnLH>+<PvWmQI;^vlh<5`Sc)z(cnNsU_-!(RlY5cfx$HGub-h+a(-#Y"
        "}i=SU<zAkpqE|UINBgZdx-d3Z@mBx%6<kk0;E9DFEa9{i!|I88p```N=Y&C5xrvrHY5(lS48088&XQ%Qt<H;14@4ksEbqgjz"
        "!)_q>m_ogY-~GlLcy;g3@Z|XkxMOU*@ispB^fS2Z-Vjvlr`Rdfaryl>@!9@Uq`7k#c)Y}yYgci-wuapaUDpY26zUj0`UIW*7"
        "dUwJ82hhYqTlPvYee)&p;VTv53Ig>001BWNkl<Z#E1wYcE~-x=3Mhwgfqfz2wNMWkej1y%uv-QD61nBlfJ|umK6v2)J4ryQM"
        "D~OAXM!Ve)i`-g{c?tV)qQEgDK2H1%8?c0;NAZ#qO&oFtrf2>Z73gs2LIJ8aquB81qx8(?d9uA&}odpkz+i)${+Cy$*lbgON"
        "q9mV?dF=<Xv#2hTC@p20M9IFuG>36#VUhvnAVwxp66#TpcgjinHA8er}xu<{&-kC24N=<I%ovO2-x{hwmC{|xEb88-DC)^aA"
        "|=?I}SMn12@%x5T*m#+pW)iyBm0u<|IJbQHrKXGO1P^*<;8AQvB(K&dIMnOl_QedPmUc0mb<SK~P--cV<LTuP@m|SDllkcB("
        "hhnL<tRif?jEJpm#vTBebCjYlvANNb7HP9l#;u!I(5RQO(Qf0~r5mUgt0<H#+_-rKU;Wy9LgnXX=lYIZ7{kd_umsm`+?BVxZ"
        "+;b*uiZsz)`7|f>f5)W>UGRL1BL1iJf(=Cn_%<$>j+c}5!>i0J7m;2aFJlRDxoWMoRIrPd1EH@&&2;3badr?m#K)je^!pJ&%"
        "Ie$!oAov&jY*V`*W0)#pTEwO|0Um<f$UF&u7J03Tqj|N?jOONW0fedN7hca#0^fGD1ZUF+STB#E0TLs8|N-B}S;&$QKIe_a-"
        "tv;XnW5AN@!c>66p0^xR(T9^&M5gy|x{cfR{Q)EaGx9_gK(U>Uh+*DS>IQziyNjVEx&CkW>qiG3(&OEzylx2RKV#$g>v(ZX~"
        ")7sawOmlb8JR&i#P$Y6aJ-d65bc@EDvJ!(KW@(@iE-8>Y>W<k=lXR~$BMV*dMZWOi}prrUx*r?+}sHaa*?Y}~WT`+_0yBJ{-"
        "2<2SMnJ|kb<m|khYR-CHB!Q1+p@^Mo4Qr-_#dwSd&z~SsB9!wc!eD{<cmQWH5$Ghd_NZ4P3x?e=LGOx2Eb9bN{O`xqnnCntQ"
        "9>pZH@ieK(d=-B++-gW?+i7+gK9KHF_;QGlx|Tk3NV;WpqRE48Ka3OoFLmMNM|cY&QBPj)9s2-`_9{Mp+|bQw~$lY!S2Vny2"
        ";blDXMk|OL34mV@$fIINLwKWH`Z%Yj>dOdHLBoJ;v<h(I3nNc`+Q01-(G`Gs*W+9ARy(ja#>Fh+eExE}+@0iJp_22!HXM&aA"
        "x@K07)DGOH?Dtp>jK)pzmjZ+#tKe*HG;)jTvZa+ZwF$>YJ3hf;WZUVyW+Q|f5Ztd)^t#8n*N#`P<h&qfG{J6J5x@Aa{B`LdW"
        "zSU@^{0$nf4b40N%%OvVmsefBiBXfbS&zx5Bc~pcj;h`KkC?+nf#Fv8)H+yz?VrJ%vjU(gvFkG2qOTOn7nvI;Z?9{B_TdfD#"
        "gC8%&F8mjtpb?KT*na>snn7Wq)ES^v-H`D+HHkdn1kpld7j#NWKzqV*u!8v_5VI4p4=ik$G}0OOk*}9gY*gjFX6K+;I&?E*;"
        "?YEr1Y{j4aL0~x6||BKqguu?rz1!cxIT;LIZV|Q`n@|@2$m=bv#}*z)`T+GDtT<QYG~CO;#{VtEMyUskdD8ULV(dqbD}J$^`"
        "_y5&u+|Y;Rt>jz+bYE;#!)4lv%_`6pkQ67(7pe1?3RB+~<sh5|oU=(P&NzD;72c?`9`JB5hK{egv0LVy-+aBH2EVv(6e{qfA"
        "4X{r~E*Dzq*ZWfwnou@GB1C$kP84_&`@W3CE39#mFEmT2Y9J7TMk(UHB<ja@7VR^71G*MD(D%2>d+ZnqJg9bx7KI35m>n0a("
        "N-K>yQ6g+>vi`(06ES(W1vl;s18Md$A!L7WDY3Bf)K_ImFsglEsC(q=dn8oX+2qqJ3ynX{mr+Zn?VadsYjZLkDbnc?>dlGQ{"
        "+WKW2-}?o8cb@67(geP@Ktktz6rf#iAPIfMo+n@9yJIXvM=~JGIS=Ld3^i?pT5f@=K0{fVz(@wrqA}o)VCf_UEHLN|gmd}w#"
        "UZx0Z{U|dzmGTHeqZ+G&z`)*Nw<sRlN0m?Jq&t1bUVk`Xg3ghGeH#DdIBT$5jz9SdWRSsKNoOy``VX~Fn3syp51w33a`6g1J"
        "K2!CJlx2_bM9<L~|sl*gC?~T|E1f{{y=pe~8(ji$c*tz=;HiYVo0KOI*En9p!clwaeSkD+W>{f|G`LvVRE0(lMEL(d!@L<<r"
        "O5UaRBy)h@iz1S!GXgC5kx!{x0iwl*l|a-r!F8m$)Id-v;Twl?sKd-w3$zw<rxhs1(SaB_T%m(O3wOSiSQ1|^P=H*#=hW4QC"
        "V5GVfZ7oVYe>+2F7$-RPOX>D0dzrUEp;;@uB9cb9v+`!@9p3tV3u?yQ!VCNF7w@SEtsg8CtkF~Wtsx`tV+lZD+oOVy~#@lbA"
        ")~MmiwJSI|J3^F%SojO{#}lk?ZQ{;rZ{ga_cTlNZLcFY^T)&Q7xrHz(!V7Civ@N)49jVnub!!Ky&9iuxCCHbHdZjRSndpmhg"
        "^ry7(UKYfLhfh+SVGsbq<X?bBLWZ!68&6zmQjbvE)yWDjH%8~*a{bR>M7Xeh-KsuGtgHt5HJ}YL?~nt2ZCf(04t5rA{Dr|2Q"
        "%)WX3UXK&k&BDBN*+X!4?NyRpAm<yMpmxf%z;%YkdbfyMVbD!z|aZe|(JHqa)mW?RB^@kgv8d50=oZ3ML-MMAuPZQ0-!XWjH"
        "{^nj=~4BALE`-+hFubp^ANPZ9Q?;7T1>vm;axpun5kNuWh0(!f9=zmD;QW28DFGSjH_ItQL+OX4}yRVXSf+z5wYS28Qx&go9"
        "sX@<oY-*SXvX5&$2ujN#>idCeVhM1>w7CMq$w?swrQE`u9_aCA$d4Qet45rr;hY$a0&EWV?5xp37FEV0ftPMr45q}TnL*`Ja"
        "mY~=se3Iq+L(vg{Jfy^f9?St}f{Kwt!La3kp)jJu<Vn#KKqf`T5+6ft0pm|11`eC>QUfugL81_*OD5VLu0%&@3?E=8K1MShB"
        "I0X6%YLzio=+VP(+5lp1~WL*IcnvC6vCl5&rlO;icjcN<cNNmpwVOtKgG$@k8q`>;L^5@-4~yrp0@}Y!`c23f<*w^D&qAw-j"
        "Xrv%=d9N9AV+dShx|U6A#WbhNTzbcn<8MEw4$vR!6x~M)&kovJ1;48>PH~(Xb;OR0d2lw3yv((xqdH!lM|c$0wK#dl;VXqg}"
        "FKsxcZh^3XJV`fL~F))r!|2)$g#)b(K(${0_lVykBX$QJy~%Udv(0Th2OpvEg3momwNQ9-Jf5H1ZUIZOC&O0qy+cVHPT!L#B"
        "&ay(S3Wt>jVVB}MjEg#0@0O^xo;z~M0EuNy5*WsBt3<+Yj8Zs8mbHP<S#99K93|PGLS|)j$x~rOPV?5v~wgjJabQW$=h(<n-"
        "-lI>jc<`?<d+{-}klZb1cMf0|YT_)NdUNzAeaRhUW^1)vgPAL!XqN=ZW6{9k6BA&|=ynnKIGc@;6m_((Z{thfcn>}z3F5AlO"
        "Xwb*!eT^|o1mo@u^7(a<(5!td4$yPN~}|g#oR%(2vD=j@FpzMW4P0Wbj5T%Cx^1>JllXTwQJH<XGSIWV+jF|Vkr{((>Vq+7c"
        "<^V)az&@h$}D(1^GVIwfQ+NI2zo@L!nZ{csdmE{cJWC=PegII(X^U<^4{eFLhtk)3I35Qtk~_hFxKt)XYWdhA^3T$wUx#<|Y"
        "eR&|zu@oS7@Q5E^}`BcoV@9X2t}GoXj?YL%l-uGLv5o1YW5p>)%D@H;mjod20FZqu~njeno_G{>ye!I7(%6<v`3=bM!1bfAm"
        "#I18O;LAOF|tj3fqtXR;kio;dW$3L_9`{4E#qCp1(H%7;IpjlNh*U-(Gy&3r6@BS9H8U>7w_i-?q<LxiMgX!)g3`fMB@ZOHG"
        "dp4BUR#;)8ca5Z(QOK!?j*qauwD6rTe+$v>8Ir*S!FY~ueB;|#&sPz2dgz`ULE#jF1u{p;%Ls`x!MuBl{YUpPIXS>iJ&#H*M"
        "m+1FYDcJBK1}xrxAIeL=_9oC1#;m4YS2fXf#&le9zT7A=Gq1nvjEL*;Kv_+id%1dfZf9Z-g)m^_@DllKf<e{BSEr|Gd7#eB%"
        "15&w1<EH@Bat5dGi*YJbEl9uP}`8^!a1l|Li_AL&3G1mr-fe;f5hzJbR3-Ruv`7g1_Lttzu`pjk8_|%Kn#p%@{An`&&zp(ow"
        "0hz;jTV9N`Ka-2c(PKpM?a%rm;kg_^ifqJ?B3m#QUf-q=C;auW+9#G%v2{gXWmk_46YbtFa(^C-d1*S`X*vVj--6ZFSKxhQC"
        "_w*;nqa`q7QMuMC^hNes~9_?eJUB_bT;N;{4gKh_pA3PGLec7%+OAWND>v;8SAH)6}@4WLq_76|c9gJZXO0utyoEQ&ZoZw5Z"
        "-Gb^2kS@B=)ROjnX4%n=Wtjy`CsR1i43lmjg(8#SBk789d~xmSCU&-)s8$I$j6@LpzyH%82wl22>|<|#AFp1$!sW}Cgtv3rJ"
        "wc;U!{+t|UcEfPy?YOEayrKS&tBr=kDuc1o9~_vj2L%Q#u9n>i48wxk~)Qf6d@8|rz5A9U}_d}jNYJ5Dx&S&L9#4L^hid*&Q"
        "1l?d9V{;+T3(_zh|5kIT@dK$2e*fDzS9Ecq-?qj}TE>g*j`^lwqk#2Lw?HO!HEpFGCqm(u+}27qI;kSm_y-!9Kjn6Xew%HX1"
        "-d^Rbw8vC(K@@8v$`%)rZ6q38vSrY<_88FF?>ijL8AF7LN4T}8fJLx}~M8(}b>VPpG}oJNTV2)sEAHA2x!5juS&?g-Ij1REX"
        "}gMAcC58F*sx@G#(N43mML%M4WL@C333z+!<RMV1ExHupc`c5*ZUKYoc^(&~Ql5XJn$Va-4GWJ=OW#`Ntd7iS^CrKC(qXo52"
        "6ae!y%rJ=<HPuIJIYTQvMbkgRT6l&g7HHQh0*E9$kmC}%Ls^V5kaswqp;2!jZ<?@qk`~Bp3d1sCR*Eny6+C@)C<}ZJ1PQCiG"
        "d?5^1d@7ibcSm;Uq?z7P_BT5u*oc8LfKYM+%}3zM2Cu4F@-_KziuZkDnTFh;0%@V3sjwBRKo!ZOFuKa<ZJ{+NpjFic3!#?gW"
        "gagWOQzL9LX}GMq^>B;^pB1;+zV*lt-goL#31h!YLYc9TTT3hm1kz4C{?G)QVNn=rF_b`0Nbb$ppRe1cT`WUYz3eq>lyRYl)"
        "T#`KjO0xS?d-0d`+}ZVt*4hN;Tw_O&}VQLR=mnv9Us3{-11VGnVmBC3EdS>ny1EF&Bryu_g26YRm|>o;-l!4qs=z78)1rVC%"
        "XApBgX-;*&_5GvAHXVb*gb<8Id3<pEZ-4NTCZetPai0S0g^I1`!gtDgOz<j<4OLo4~3{J~ymEN#|m11%997^XEX21Fwwv-43"
        "LR8ZjQ$<H)G0mflB-UZ39#m5CHAMpHd3|b21t!fK?A*jWIH=NrT6hbg+81=d^ju7zeT?AMuMiIp5X|TBoj^8@e4&JVF)x}tG"
        "PG!tVL?W>8l9FL-|;z%q7;F@#CSTF&84xmhF6^fw6AWWveCr-$DhGpM$mKxp0mJ4vkiZ;KtVGwI_*pD>^SwYSOzjmB0--{+R"
        "*jk%>$%Cg2aolj1qyhGU|*!!>Th>vP?0Kkhhe9x~UC|#r;UV42Am)aaTzHx9sd7!GbLe;RXTbp#w$4&y=DxFkQ@0Di<)Gj*("
        "}VAqoZC;f9`cycwV_!hZ>5=g2$@i{^dKt}=@tcE&6<C*k9^U?5Tffm^yE2VjoMIiifY{_?&h1504ine^d{ov4eWtW^hW)#+N"
        "LPpn3jE7AW&1jb66BWwS8HYWexYIJ#VJocB3L|LR=9CNNZZ@%Z^M%_ey8DqRi(Ve@1RmEsD&P)=LI*{Py?jgSY!8@4kJ;#%?"
        "9_HO6ECzE4r6<Z_<}NXh8N!~8akCIiLE&Sk-9)ta3hFFI_uvHna14LGz-&Ci?kD$g^yx$Nj!roBm(+`xz-KxLmkA0v17*vQi"
        "9!GL2xUt{y<(zOH4yoI6zvdeb^!12K5|YM)x3(LvBbE4g0s#cEZe}%TX)0+^#}j!AEC8z1=Z%JNDcnr5B><Has!_|e1zMt-G"
        "bxI(c7D#-YUpphieTFAVfXvY;9p@XInb;)J0#qvW;ukuE^Td9}RK;;eFh>bs4Q%Q95KiED~Biokb{DYZ=L2`UKe&i`N-tCA6"
        "xQc_3LXu<Y&O=_kK}znH-wcscgO8EU90$|VciS9WmYbtb(O5#|ykCjF!e6w{QvPlAk}zdFFoiSXke-@|lD@UVr}+9sN7H4KM"
        "mSl=k(%{Q;0-LeozGr?GmM<eX*9-v&V;MUDsf|v>Y82xS^aY#v5gvHFojqBI3w|5}OoAyRacH7=?fIJOQMh+!4!r<T$4j=sj"
        "+QyBw?^FLnFlMb@#m4#uwzk(Z2&u*~#S9x;O<ccz3C(6j7OBZ}EC>wh5`OuMk1?4!=ypy~<jlHgi<p=vcUJt3MqN&A{ozoy?"
        "cvd}%&?gZ@SA_<Yw)8XbUlVeB*A%4hA#qjKTE}eO2%1SfbQp^J1WeO0it;nwE`-3L&W|nPa|5^>mrO+PE<Ta(P6hrUq6RPX4"
        "0u_q$w_qRcN>Lia#gKp65$4)<C0P6_$)A9T@Q#Ry2a043S?R1J0*dtM^eV_7VCoF`GU`9CVN)K#${<c!^)#dw`>}A>07yj9o"
        "n6J;r`#gm{_pWQZMUHP=xnl=0}%Q#^h80w*UO(N_@ud3bn&h2u+BUEVIhX6SFcgq6!<F?3{;I6K>u&Y_+QaMF2>MZ~Uvjzo_"
        "z@h2GjQz*8A1qJFwcKafzD%nFBiT>A+*o-tS0kSgk;Q~sn()q_Ec8I#46-DDb?~I)y!f_P>T6NhBIc6$_Q`Ex&T0uwN>h39u"
        ")X;GZg(YUwnZz$qKunjGD&e%&=Nc3{PqBI;x~B=RIoFrdEiZl+j)h`bia<JmX=&#*#;C1Xm|{405HO1^XQREfAuK&ku6dFpO"
        "fU-&Pox9OYn9+$d+DJlI<X$geh(#fB*7>nnl_jzXTfn;FfyPv2X8*Z+35*9hkTk6%B8Ag2eJb}eGY}q{qYc1xqwQef@-^lB6"
        "UPaP-#}-FUk4Qv6y?}hUFNCT0F%taM(QqOb+Fi5}i{jSMcKbu54&@MwhE4Or`_T3)1Rs<P1sJ;24poW#%?gsQsJ2`E@BU_V)"
        "Hf=vpdQF`K!PA**WSGwFg%+1Ol1Z#c}{f?<sM+B&=_#?9Mz1oV7*dLq<#Qr`WLVbv|9+Byt-6Hi_pg1~Xb%%j}gKxeW*Vipi"
        "-7Bs5_)huM-VDgj1`K!nXg#04uWRQQA(v0H42pl~4(|?Zni>KI3L)=<lL#0HJWDW~5v6zaX<Yn`-Ef#tjkzSd}h6Q_?z!c!D"
        "3NKQi7D|W=6LWWts+~hA@em$8L+`VnBRP8xEXH!Jn>h`oyoGwDjDlrlKaWK9#4rduW<a{g-Lj}Mj&NyQ=*`9$%tyHQ@Da9eY"
        "@$>z;pW|2xN>brp7-&1gqP1=NS7&z61m^mRe+hpH1ZLqsibVM&|@YbzwdnFBJ=|IE~gYrBoy^C$ekL!h#}I{pW0ZfmPI?p?h"
        "uP*hM6-%lc@nLfI0f-_>rS&S&)PcMn<10*I(<>8rHYgarw$+(Hgea+hPD&+uTB-TowZfuVIS7ByW@VfD{{aiwAN55ObA`%o$"
        "QnO)HZ-GUNsIVl@7+;GhhKIx>D;==)Nr3AN?CAiF4}Ull$V-+vK}!LPrVWw|QEE*4y?BJ5vRkgd96tH&2LV_*FH7k{3we(h^"
        "05d=IQV-`keU%e@A=32dlZnq;}`y0RURore`80<d9nBnuL0#&mmV=+<<)V6P9Fq<O?{Lg=X{+sW7^#g3x3YZTDs9wE`(@saO"
        "!&MT2{EjTdd@d0-Y?IliT#K_HI2Oh<NL{&d700K?I6B@J^u*?N4UM{ia!J8re2m-MO_6&zF4I7c<=}tq>NVJQ0WV(e;pZRzQ"
        "abg+;S@jp$<OiWXAjY6Hbr*eI8)4~ef-{k_`7)fotwCG`x;J<_VD!&zKXSG6|Te4oGk$1!JsciY`fW#(E6jJV?25O7(qHgqA"
        "u|0(LGEjJ;`~zc5MfqGZE>Dk_KWHWNlz7IT+NQMmmhxLNQ5k^2v|z>fX;V>7Svft5~lWk@#~#P_cpW-EV&j*Kc0I`o=m&;~~"
        "yEXR`i}`a{en6S=RalZnKhO(t_3AD_W-JxRo&_OV#V<Jz@r`0|&(Bx~fK|M{P0YvuZy6v3KaKoBPKJs&@MBAhXr+K3REOok{"
        "|3X-?!dQ<%F-~Vmoatel{Gbu=^r~d8-UqVfF(6mETv^lg(cQ1XP5lOsRTCEmt+`K9fHQrB-JHf_g3s<geV|~4WAarnibc9~7"
        "D>ms$wSgc1_<>ZJtXj9WH{?X>dai)Z-u=qEm`uiE!({<S{>ErLmW~LWHP>%!KsOi_v49yn&>~l&MRY?!!fKO2yUfIjff55so"
        "dwFA#nMeS9cE&3I<}~1AcKoVnMMa!#^~|6!Jlv3E2eigc*{CE9FK7<$@ij1lema;9uF6@bG?z8FuyQ>nao7!Xarp-?h(@Y9%"
        "?o<KTojx{9|ZK2Wzb|Duserx|2x3!dc?vbc(sFpfhyP9~0`JXV&vL##i2XOE^N^?m#w}qvO+TBr#z=98cp}t9^U>5?U>Wz*`"
        "a^KADiPuH(wq4K!*sEEZ$<(F|ccMR#}%-2~cOYnXTrdeaG}t_P!17FZsI!ePqrcXkubQ`pXRaakdjxkrU+FCpL@1D|)mKG%<"
        "(7jc9ON&qcGk#jILQ@T`TB|!r&8vX!lQ4ecjR|>L9Fc7DrMP3_Hv>Qz+z!?=&qSfCp;dp^)XgF?W6p-V2^4w5UBZPTzq-3#3"
        "?8Z_PMU50i%3SDRSkO!xx|zrE$*GJ~n~l1>w#8xz3&)l5H_Nw-<j<7QNNCfAWP+04L)Gs|QC18msHh2)kO>3i^W`y}xtLB}0"
        "jV;VkfFnjhM{wqMG=cJVgPvZ;uhwo5vt7!%B_lwg&4`P)RrhWDrhuoasyx8xr*bXQyiamrEB%-@IZb(yHY~RjLw{njg2krzT"
        "6eW4BgH|Rd8{vR4ZsTo6?y)J3A5JVyToDgvHx$y^gId1{DXg@UV-*Vqi3wVBtEFJ;-r?p<tuAwhl92gu-hq=GY`ep;$zz$OM"
        "i+?&Er+jmy_=qTbqsX0>5g?m#c@;HWdk^Mhl+v~czIT`bZiK7RNFjg2eF6|2&nr8YHXJ|c@Wg~kIqa<fil&Y-r91#yUC=-|;"
        "0e}KZIkD@<8Ek~8;5_aA~j*KDG7JVT_t@O)Ew(Gg}%vdsKG?h-eLSqH>gH|4{m`?)K^a#r21f$P>hS~E^P)c2tO)j7XG-?$z"
        "YZZAecv_e6`Z$ZL;l@vFfgBb^Anl{ijX3t<A;vsfptV)U?YHg-BZ_XVH{X62U;plx@Y+`|;Wz%h_we>_-oo$y-hYih{o%iWA"
        "B8v@4xktF8QGrttCaVV25%9<ox7qHBaAi24nIZwe8SjC;ynN|4VhX&&J<TQ7N4QKW<Ei$GU_3C){yJSV=R#Z=$0XeUDGyEUv"
        "EGysHir}!mi5~i_#@q+uF$Dn=DhhVl*ab5{nebwUc2o$ns+f4>u(qp4r{VX#L{4rjC>Z|1gVI^A-+Vmn<uGZ3FlY(@J!t!oA"
        "EisjIOe-(T#E{biziVey?i)3^_?P+7$%tqQU%sUmZ)t-4lxtO_?F3|!!wtsblIEn2#Bv%y6j+G=EZHga(5)^#*6k>~30<P?F"
        "sKx^$1cK7#i^Y%^r$KQSn<3~T0E>EFc6)j(k2$T5?rHyMa8td5KC!Ifg-sERhRTT0TIxiof*51bPh=tGibB5ZgDC2sh!W1wx"
        "lMuKL@|vYKmR$*UU?=0DbUkm}yo7Im_XCtGIu?slg#HNil7`fybC6JE1Nl-BuU@{wpa1B`m`)wsx$_3r*S7GhkM85oe)tS`Z"
        "ePKzTes!;{nf8Nh3f|Rul~#5$JHwv5)IU9R#C7`Y^*m$(9Wo^XHTBU+Egu<MN90tp2Ym|P<HdR>xh>#oOSl$xifL5@9n;Xsj"
        "JxDYQr|zbze%Si_#k6HMEfTwh9{tO3M(BfB3)Q;Ngd;Qc_SbP%Bzkj0R%JGIZdp@4q9gILa%IkB=m*ovr<4n8@UXYh|a~lQH"
        ">ZJVU+SlIGOiJFm<2zL?F>Y&Ik&tX{2P*ze)y^=krd-`zbxw?D>w;mNf<88hX?$AbG5JNj{eo42lGZM`l9-D`JmNHNBPa=lS"
        "T8hfZ&3OWbRP%jy%7BuLs=7wm;cwsi1RfG|V{2{h?S}2rKJbdsOT)zmQg?76od?POUbY>o%4DfsZ(f80FOz`lt$9VB-4+Sfa"
        "_4N%o{eJezL(FC)fwHl68pZ=`Znm*=iFW)M>SYg3+=HGf$VCRCBoEbC1GH^GYa&cdBz_JR7-(B2)Wt}OvFV_TC!c+cnPK9sf"
        "A=52OE{9t^352Yt>{)36(J|OO!M_?YWJ@n(jg-UkrsFsU?TeFe~CTd*p9hfL?6V$X|YuY1+Z%G!gKZ!Pfws}6_k`3=4l;T2+"
        "TT5i~<Lhiiw4zVK8tpTjbyc8b&h*ZXBRkGbF@!9yqxF*{4YS1<p?UvXL{cien3Q6)n^JJQp%0h|!BBfZFpN42DCL@;+MmO_Z"
        "%7(nLeI{}J%)001BWNkl<ZGl4R2ut*#zb{YNQ7-P@Cc%lkavZ`|9V}6(e!RH7un;Ja+t}IY9@%_qqDWT!)Go0h1vWEJKkevz"
        "smoYcKOi;^BE3X3;6;k!r;G?XKQA-D?CIbl$x5>B?fMpit#6qh#7)Vd9P^n`$nd8Be=Q76S`1XxA-xh-L*4CB~zsKWjVUi6D"
        "sf_v<8^f+m!VU^uo^*Zj=2d-E)fB^LALBD6#`>LiaI;Z|+N_8>hq-~8#or<l#E2cwQTE3&t}KQf6yh-ye~L86xi>q29IbH_W"
        "1*zD$R{aEjk>VbSUB@~nJ?H;aA6lqBH|`FpL7k;JlHy{qA4VAJ<=rK(o9Qe7RxgBW7mNiw;*0(?uAIg1i_HvZ2m4f+N}hovL"
        "%Rv$YrcdjMIK!Ht}VVqh4P|YulUK_~vhZfUDOxfu)CogMH}^wcAaM#t!;N1X>2j+XhOu0f%ETC5Kl>XQ<Swh_t1g5E*yWW&1"
        "q}u(PuRi&6yYvJ(ip=CH%`_Pa=P72JHUhBGI{$-EDHK+AgrgZT@Dse?4-fsN5Ult7RQPTWWas?0XZbHO_k7`znKFvj*0*eT}"
        "W?!UrOvOqZP;ac88(=Nebw}_`ua}DD(kCfwPiGvB`Fd_O-j$x@KGYfDN(gY%u=|T)f2u@!hIeCJ5I!4LnNi{F12x_M2xTWiq"
        "abz6(a--!)oE=IQQQ>($>U{2qp~L4`*jl32sN=VO_jmBiPk)8RS_``;`zYjX%!3YGZ48FT@IE>ie~b^l^Bw%rAN?WBRy_lwi"
        "fb~{Go{1^up1sE(gkHFl|kOgl4I^PE6NDXW<kQZt1y*GMXE3?nef(7#(^1;Kg$edWDU(V?3}Pe%9Fnzy3j%cMu7*O1v<ll6k"
        "P-{8(|Uia3P(!9Hjwt%UUKpIx&-pm>D>lXC#+|O4BJDod<&p`hu=&7D8mqC=$mLx}Fr?EW$VkQwWunYn=v;Ov6RJ)~Y~S1&D"
        "J^;r%Y%@AI+d3XieER($dC#ZKGmu_~%o1=p(kb#YY5$Li}=TC&y0zSylB4F}Q*-cSt`u|U!%)+s{Xu8Mwa*dJp2>NzZl-O0f"
        "u`iR<Ex^T6uz&(8RLgWVgJy*X^v(-jfi?KhOqS#i@IX(V={7zZHs=^{>Cn6v?mRwOzFSyPaCJzux(VrS-gxO#p?aDWi=rcs>"
        "4Bg%_th9+RWC}xogM$N{bx#FJ!}vB{m;dCS{IMkM{QmF%7x>P1&hU@^(f@$of9GB4c;3Bx3wK|;h1sx!N&g7-YE>pof9G58<"
        "K@ejaON}IyLV64YvN#d?k9SMhdY7G>n5s^hu5xNg6B^VL?)(-9?T?<=lB05sznWrwQDd^QzF}<M1$wBhhW1psv=)e-2v9@99"
        "(sYtx5r&Gsb*0LFmtrFIl*I>vfonv>Obe@L-{vDAEXrRGj>zXjK|@d0mI2nG~|K(OB-O$#^X5`Dif4N5A+8o11G$-n=7?k&o"
        "|vhRL{(R%;Du63BYd>-8lknw`K*pXg(4y@|_LHt`$ZcwY|4|NIC448@X(*Y4iLWHLhD(lDUeV?M{Wp`+SbgZBD+Z+)Mq7?m1"
        "~l=kQ;!pOnx+gDJl6)_rhpr{;MagnZKV`Edg4D*?XZf}HlzVe>LBa8-9j7M`3y;iFYEM^{FzIZ8}vhiprBcW=w3{6S#)|+>6"
        "<?@z{^^lHG%K4}&5sZj!`v9q~!ZQp6T&yXIO%_;-hDbXPVLJy1hR^Zj!H<NS^!7KuD*(z>Msx;yP?55I%bWi^e4J12%1uZ&g"
        "Gim&A=6lX@pI={XP*~iEK*c)0qJRsoZ^d{(OQn7$9=#*0TYMEXCqwNz9xBs)3Jx=kN2>@*MpU7!uK^iete9l&kiwjV-eKSiN"
        "(_q16v)AX70T}<o9G8$*}_~dB=4zqjSqHWbT~a5W~?(UUbKCr3*Qk&f&~m(Weo2@Z#l5(M&m<Tf2-#(XsHT?OWpT%)vacP+P"
        "l>ShaziEzuRs?MfvW{nv@0S@)2mla>22bFIl@#1RDF&QIi`%S$xThLG!(R}z$!5DhqJB_p(x0qWi<S~16eeb@o%=L}RQU@6l"
        "*FqE9S7Iq&v4&(2&cW@+KSKVM?t;4Wv)N4)A1o9-pZYvk(ylF{ZpPZ-}q8u-=2)Hn1BUO!bY&DUBcRFU_l4Wfgg$i2*k}kkg"
        "ib*|SJVn_bpyHmQ%C}&EQZz?_IhGPgO`^OEEwcdih$9$JkOJHYsafO(b<Smxt_Qndbfk^uV=Ne4EhEb+;$?)fFl|PNJRe1)f"
        "Db?XB~DL!qW57|;rh-t7QQPZAil9+C>8Pon&j)_F6Qt8U!1q>V3bNF(HD^vF31a=g-(iEt%OI9KgD!TYJXkO2}8;U_?+hqB;"
        "3HG7^Y2_>kO(v?GW9XEmTSc<e4U%1h}%jA$Qixy(4r+Q#97DAkvzM?OPZHdDPa{CC0=o76p*oSl>pNYG|@UW>ul71pyed2q*"
        "4BHWU$VQ!|sXzLdbh<i!)XFP>oj=wsBQ1yU~3@L}hGt#(W9$H8a-PYESdK2~c;6gp`cO_m)fSdb~?D6+4Xvk-(HlBJJEK7n`"
        "i0KxvJ&`zGBN+k(3C+ZRlXD-i?>${lD#*!t-1Dj8fX6Van;wOpd#ilOtA`u+Ej>!UBw=UuO-J94we1)%k@BwbW{yH`<ZQ|D5"
        "t2muK#Uh!&i5Y3bP<tI$x4#6lSjQW0eHlBKFX7JZyV!eih|zGu5CDYCAq^R2WuwRuaFK{lMLJ7#G!n$j!x}R+OSUbA6#Ll$y"
        "Hb)B3h9dR&r|9e3%11P5Cv1H(qzFyXbP)rqOn%Tcs|BbU7|M{pxSI;OqjK83R{guD9s(B&!PrQ99Gow@Q{*e$0#VzM!VFdW_"
        "m`xzAGVq_Vt-9NHn~ZNKx0v=>&C*=iM$AV=PQAIwm>Zz1T6kI9gnFsxEfZE*4X(uGk8naZ$9t>W+QUMS1c2uL`@1owF7DjNg"
        "j|<RVJ(TfhDH;CBx(;hJR^<Zxg$)<kCU-cAKpx`4ZcxQ%(x<b&(9R-lp1knZHF=&RHkSS#B|rybmR@0+M>T@#cAAFD!irKRJ"
        "9WJz*A6DMp<I_9Ru!rq1NFA&k>WUBa2|FeIHx8A-3%K|=q@N+23IX2g;($U)AKSZxTl<z^a&agkmqesut>kg66SJ3GU@TdRs"
        "hw@t0>s9&v*%iEc?Girv=x4Zl>oN@LWt9{kee{bgnZfh1zPW{i!y{OB0ge+&(}wb$Qn3olDkBI8x*lUf+ztz%frDOWgq_XH*"
        "xP-D)1w2F^9CN?{}~d03aU$W_^4VcN~VHo{}_i4K19-aifD9-tyT@8Glf6r`WT53@i)HlfjGaJ7LvD3tTkI$Z?<8pIZXQ_c&"
        ";Nzk;YnEx?|KU@4Y&ZpRIG&g{~VYm)YsFar?$C?C<VkV{Hxh?|qE578zyhqV=B69Go0?kjt4;baK+j=G7Z-a5}Mp(Wnp0&S5"
        "z0$+}wRltg0}w18K;dsr-7n3gTl0L^ZezE2^3r^`{<9I6(>FcsXoby-G~@4ow{bRv4)GYkh~L?JiNBAShL>|DBv|K`8_?{U`"
        "Y!7@uQ^aA>wi3s@V;(Ft?yE5kJ^?Uf>{r7~I^XdJEXf{e{RLl5h|MU;htl20T3f6Nv^e7bGj<;OGBk`SWR13(5Lo}U3_<KJ`"
        "F*uZT^yA|PC^pKdUV0solF!0&wH(i(Sv-h@MQ4kMgh-$3qCV$!pWA2!&MsWDY%F(<2ZgfC!opdqabwTXik~iku#aWfhk+R^T"
        "}AI~jzM>hpZ??{3<r)-^$Ud-8jT(F`wMh>bMz_THw}rLqTYx6lQa!s=W{3-G1|?dyy(}jU&F22tipH14VNSluHU#R;~ct<Sd"
        "8$&#egBvv)NoWR}oov2M7`s)!Jn&)dr%t4L@qa3)&dW@`%(n*0;WdSS=z|3j((!y*W&X_Q>3o^4!SS_FNzKYk){rh>6}Vb6x"
        "TTPSb;~=rDLQFMSjfy5UBsQ7h&hqwE}`!sv)_3?rOj>Cc6aBqvjniDO#nnG#`&*gl97bb3Rab$fymSa=>>FA(xS-8=j`9v-;"
        "R5nM@8akW^Iksp7bnIB3991BOby$PdThBLIv76NB3EpZa(Tbq}lnPub)c_5gflq^tTVu05{eQ_-BtI-(wr3*^lWul_y1gc4s"
        "2}RA+7xf1{bccP>Fw(Kb4Z`BMD@W}j{c;(TiE%O{yRUDPwU@(5zk|WBCkuk&Mo_~g9zT4F-e8ikgDO?j8cn%r8;vSj)e36m6"
        "7mLx(M!1Vg^V95qMi}P8`A1dA~kI=WL6Q+;EUT;Q+dDY$Ws%g(8)z@St@)eZj7<#WW_5**kl%+JI`{uf@&#`jd~f8lU?i1!h"
        "z$3=nm)5@)f{dM_jm#d0K!gB=#a2n;WP$+E9%WDz!~m#Wm<!Q4BkDqjF@*oKyZg%oU{@TG11PphI(p-Jkvly-z-bdh`mGHx$"
        "Tnqh?~gR>nrFA;p#xxG-vY=*0@+v?N%Xr5JL~d3&_qh^CP)J&qpP-Cm%O46*;wpCCSd410P8Gxp%8F~Vhx$zm!Dw;UN@%&H{"
        ")+te`&Jmm5gYONMD%ffIz!)P%_m@X0MOOS8*{&&BQ+ppio{Rj8)5C8N31Yzw2g{=hh^c2JH3?aFWL<#vSCUXa;^8;uVAE_}%"
        "^M;D88!hZq-@s4*?58lOt4hi3qZU&|tyG3><PlL<Hk}DspIr<VD%7duZ5~=OkvvJ?beS@Xl73Bwlsi#?#>Sd}THVM83=J_ku"
        "9ks~opt!Bhry^1H}pm9&(r}HWIUd-laSDf%a|o%kOcQZm}`V2h|aZRnaxLp_9=D8*_f1ZQ~V6Uwd^+XXEt-D7!-6evUnI^7n"
        "|e#3+%7Yi;eRlZPle(IU&Eu6}wn8UHm>5izq($_g2N;s<>I{&sN{_iyF06!FRE1wlW^93Njv$*LN<X4hLtWGoErKT)Q`(qOo"
        "xaAKbl!<@`+C#BQv~+C|w#n50nbir~b#uCIzpc2&(_CTN7Sd4x|t`S>q%=vH4R2V{y#*j8uvr)r_zDnT_8IPB`H3Ci^%6fMR"
        "3Uwc;$J<oO@B1fXB5@6ws@Q?rT|Aqa7J=7a5l*?7T+TF*qr>~GRY%!qqdP9jtY_F}O*X;>|ZvS9c@K!HhJ;ml`3-xjV$H)6P"
        "IXlITn>Vp@<+|(--Tn~Ar#%cO3&g30Qne{C=!3&k93FKLr@T%I_{onyLEdN}jSGkZ9gAsz-Ix2AO-9(>tmDbUkB~P5<WvWd+"
        "so1flm*TX9^&CI{utiDQ>cqEHd{5MzKg({qExWq%%}L;2k+t0gZr{pvZGABSglY(vr?5XaY`Uwp6pAy3J(UwVg;KUJD+1?ii"
        "Hx^+HKS-HME;e3`aw3ZEWNEwHw&p+Q!Epe}*6Z<d?D!Zf{+dDGlWe>;}?(e(BOBAw7KZ$tR+5zJB9|bPLbUs1Jweh0hMppee"
        "d^I3=>uu9v?*nT}wXI;!;|n$0rG6&r88`5Mw?h{MBu5yLSIl@%bnBD1NBes3&oK03j;$cH|2-4=+v6q;(HU{ZKaP0JaY^(x+"
        "e^Gg`f@zFg)yTzCS6}!7H<>s!K7B)=A7DSlLJj^2<zFCE8=0*5j3>MglM^L&iP+vMw-4UKVdw@i@F^o%aV_h7gITErNwIm?="
        "Y+<1CaaC+_Gs_;7B(ezM|MLRPzJ_Bvc6(&tK`ex#aT+EkKut{$M{`NJPogOdJwTygNKw%pbn)4f2O{XyjU0~82<=;9;bknLA"
        "mXS{7ZK!qF%np6jv05Hk!vyDxO)RPZ{5O;8`p*My=q-wy>d;0nJK!qEL&Rs{MmV9P!l8@8#M!_DHlF3@Ot|S!iXvNWU-WS`T"
        "AFoC^eYHb^PCSy=jvq>2;lXJUo1jea(#As<N`GyO!?iy|J+YLKH<nnh_~VG8@^9+1UJn`Jz9--!h+PM6;1ZiW-6>01^Pv3(#"
        "A2?NzyF?3?c%?ml*|XEc&+GXX2BLRV#Gq^JA)-uK>fp0jh~9#$kHr$vDos$Wz5d2Y?GOYTFx%yty+OAaMu1XIpp<CS7T#_a;"
        "Icw?v3UM)~t4bcwI(Fl)Gb&g^C=V%rJ7#t;~x!{)?KaL*RO(KAjW)Bu+2JaV+B<P;0H_&Q#MWc9jJ`m_8-CYzLQ!vjL7cmMk"
        "sRQ7`MA;{c@l@s5LlvhbfqXn|Znmlz^*OtzmL|jd-}^pPy#(KJP*Y;mq9q#P5Owzgb?;QVc~vnT#8UJ+UL?F7f0fCmB|m3P!"
        "Du{^E-c0Nz87FJoyg`W8zjS;O#>kVdo3N!PFprWH}LTI$z$op*mRybu{i0P&8~DLYRwMzu3tlcFhHqn3-Gg1si0OaOXQPY&~"
        "mMU7eM7`zG#Z8?&6{^<6oZmc?hD@liD$MoZo%#Ei{`AX~R=c%TDZa?#N<MlHlhAbH_ug+ZBBs?}Ny9(5l)9mSYUhPZ9dQ=<c"
        "o`yb32s1Rforf~0bQT5lKA#X>Yo?0V@|4Wo&NX8Ss{VuMOJhT+MmlEpI72`Nn_jKzw4DIBvxh!R4aefSH+FCJp65Ta`)*xsq"
        "(_U&uf+ulUAY>A6=FuK4p4Ka2+)T-N;Zs<H4F`+p?QN?LVxj`{?VJZ&Fg*jCB7!UsbzX0PC*qj8A2gh-qsvu%Kk!_*5*@nXC"
        "u~mpnFG8=But}HJo!b%~&Vp<(oxq{KBnz?k+CF;Mx1|I1<NxuGk(drHmd_BTjQgTdg+bB4Y)Muh)$|cYa|g39z%2CP#0eIGi"
        "|>8syV%*@#=W=h;>Z8~kMJk|>mTFA7cY^8ndpO@#S)XrNXDAvfAKKE=qtj1nHx#XUqt6K?|q%mLn>kAjLzBEr6w%F`FMb3;K"
        "N%5C>k0zwl}eKX9(gD)7cE&-WC>~2h*~}g;}pR1S1i6Ap*AD<5Z039C5L*Vwa0+BjpENi}*|Uemv=m@SpjOsvNSJ2tmO!KbH"
        "UA(6wB*W|wj)#HGV>T`a8&Gs2A5@kLiVXzL=0e}A<o`=(QpA9J-JyV_;q-^qKW)aCNmy5L!Vp0#sxU95exAmfXLz^ip&B3<|"
        "*lF)-)tK$#;^`9d1Cdg)e0+X;{9wPO98L)6!{1SyzxMTzZ8=F16cIOWI$1e~m1{Uo0U-Cd@b-vuc)?GSYZ#vFbN(c(AGnLTS"
        "xj>9}_P6l%x89M1LZ{ayf>NHjo3Gx$r=NX{YMpUwG`d8hhb69qhsql_Ucp;$y@##dwoC(#j!vYQUPY1MU-qtT<E^*u%Yn4rt"
        "l_W!`oH7uoqLjbZI^5KyPy99%u*eGMEr^ZO)uk+`L`!SF+veV$3_4RZO2Cg+`aWC+$AvVyQr5pq?@+4y9=9O`N0Wpzp{hvjj"
        "Cwgj$V9$<>VY%A&^v?v&WyK8d4Ucpwp<sb7rEoD_1OxCqsPqyYFK$pUM772e>n*PAx&jDxttrwyI$F_5q4C^3+?xko)}~{sD"
        "gb>E|*X<G7X21@+u#XJ_zS4}beNe~U(~3CpBeLB)8&iA{jXWRAy=o(Wsjw#(?WyI494oSdBD-o1N*#vsAs_~=v&dz^X&VTQ*"
        "q1_)vUhi5Z!+^U7L{%6!AwL49ze6L;K#@p|_E)?IVPaomoR}ZjUI;fQ!Qh0s#=|lYdXTQP2uO7>YWpjHMi$#d(*p(tiFW88q"
        "On5VN9yDq-^m>~Z49;Y1xwpHGlamvC_9;by1V&nzoz2iOD`?nl{OAAjx9}1h?fuuVT4|`NCMrRI_Hv3HR=JLY$=Qg=CY+2zJ"
        "RgO)dGBr18DT;Jyj7yqLdIRfA!D0dT!NhIt_AFQp&<|drGrq-xSe0-+(|!8%Yk)<4af6D7;c$_-Og}&{tRK{pxUx=+W!h)Jp"
        "C13yj)=GhK@$Jf}j4~r%?2zoK$>&hI-vXmilm)Q>ZCWwp46)+Su!LP_i@Z?)Ie3N#S;>%$7GDbycwoAKW~^d_Kd`@exduT|l"
        "5xDdG6!Pztm#iDfjA$%xhxzL?LvGp&a1_5p6c{w{jgUO{(jUr5oZVxg#Uj$cEZ(!S2F0$sM3(I`9_CmfS;q{PT7ii3?DCYf@"
        ";MAxDwnh4223mjB42W^b8ne?#{zC<H9LNz>x#m<<P)6&&a9WcxAIp&Z}lVc)BsQwJR=6IIQy>hiK!f|%XOuK{^FArrr#LgJI"
        "jE#B|m2yQ2QWhA2%aC$vv+5G%!#_s^AqFJL2g0{u{1HXro*zInE7-e!0L`?~F4?Gt4$96D<;58q-UT+&IU4YwuRO^K^rH+hq"
        "efUTszodVQnwjh#KO#mX<2YwS8@yKe&x8CrjqtXM^04iz*0zEZPX=b`pXAj%FmL_FjLiWdutzMy$n^;@%-=<gV{txrj~8s>6"
        "1sO&=qJJC~-6MLJTg3a>69fhTTox?{wD%ULak>X1xh#ImdW3hpq#ST1C(^&SH)?-h2a3o<70z7ccQAfAVke;jjKt3SBx`>1_"
        "1_PwuUfsiBZYSWJc(UYy{^Kl&pK1_MEnoL@}PXm4UTnWNU-M|tZOT!!N6ifD;ac9vBeC3^!=WFSdw$*$y%ARR*<fK<i+MPNx"
        "sayt(@zBj>c&A{x7-@t$I0NceF8&ws%`yDizHrmaKAW5j9qR`xBCMe0)sRdIrQLuICtaCI(r!F@@rXAFjC4%8YEYCj0^WXdg"
        "lNVp0nuYSSUpNk6lZ>ySL=kemDo#Z5j>s~fdUK>j6&u%gVb!X5adwIa&!1wrq^__CwQQifzX_ve;k7qjLsA>#WbzC%3fSFTH"
        "o%O_;l#u7u`efR>UEzz=V4aCWai;);NW~Zh23ya+eu(<1wd_tRCRD``yG7sk6$A2e8C9u5K^v|<^J2=-Ih@+5j}3~%X`;sT{"
        "^aNc0F|(hhn__t#{$Bd<^FkWJLvby^Nw+M1d(4S%T4MAonl@ee8l$8&|4SWNhkC^SX4QQzJ#AOv)_994o@nDPxy-NS9SpI_t"
        "T?fEzo(s4RADB5J6GrRy(@#G%Hn8N0h;YUg<K66m@voYsNgEVkBQ*KZbT>%xiJvUQQQeyzum{8)aDb@8_Dy2%>1T1i2;)~u}"
        "s{A=yn`n{~RYwLpOsu6&HN6qFx|G~G>S&h-HRAIBRpk{D_0AGCd5MO-s30j(pX1RoUoC%)94=7vlpq87$qvCtv*Ozr<d@AOg"
        "*4}{xRr71e^}8GiudfIHJ9`R|;vp=!up31zf*D%98s7QNTiD#)#Lc_6unYrK>QyW~7pE6z7)?j$?e5B2)!W*^$@vKP-+W7?N"
        "WI>UXbfG)Lx~A8P*E#Yar58?-nf5Hg!-GC9XaI9CPV20F~aM^Uw?${Yd0i~W0mPR;r<)}pFMbng%`v1I60s`9q12vXf>f3Ws"
        "HV%jE6it*3hVPy~qLX)N<J+k`oeKzrKM=sVIkQXFimDIu0DT#62Y|iQmf{7nO=7ygaU(+~?=Z1;Wrng|62|1HS9ZzCgyRM}A"
        "_ri>2=&(iJ><{uEz5dWf^LKK|hszm!a7qAdI%M6=bx$;qj7aw!%1{qO$(&!4}*<HyhN@h4xvFl(@^8Wcqn$2V&v(P##dG*{Z"
        "~t`w_roZ#@~F^Z~zdaW&*a3|34>bpO}!?PGGeG~ilz6Z5f)BlWa0Jb()D_^=ew7{~Hb$Ij=Up+WMt!ksy=-|~??x9v|ip$IQ"
        "BOD%2M6^j!aO5WvC&I8$x&nE6qLp{KoZ<BJn8tlv^e=FHe1wBrw{UQ96a9W)ps{2*HB1AVs-fEGpw`_4?271O%p^j|b)fanu"
        "%J%r%f~o;c7)L)LRhddUa5HH{#&RwTL=jKWN0pn25O4fnNo8nA#JeikmXs%mtotNlzQoot@&Ck*2G3nqb(!D3s6Mcz)gq2!b"
        "}N>;CVBg^$!umGfbBg+`6+RB500H>m80~6f~PP+`M%I@4WRowtG$7y0MEt{gWTzpa0<dxOr_4_io?9>#yI!*3K3d%LUHPF63"
        "QsZp|(R7q;Jg`df^KG(<!qZs$XA_wF5WHgOCgo2hP~+Nhz{XrkTi;=S*@k8gkQU39nFpr=PMnA@mG7%|5Wi39|*V?qBU6A#!"
        "pXIqg)>!lx+ibo1i>Et1Jl|@-b2&|}HFX5XJDys$B=@c8v1ifsCUfM?oV>A@zpb=}JAyEy1>n_6-)1@b!Fa}?9akj|P(k&6e"
        "GQNdq1nS3L93Ejjougc-OK>@ZiY+_u?(oz&9*=|r!&CTL2+y$%J8wEqM1>4Gkrv(p&SEBdHI7AzXdyymF`HwXVB^R|#T^Ucq"
        "Q07=o-Sal9HgNq4`fJ10<&Hj&Z`-64S8t{gSr|n>=`WG6ke5X=+aS>E?S9p=NML{EQ{yDSxVcQMH(N@POF8IY9VzZDJTd{ow"
        "`f3dOaMxdVtMd7rr~k^{p+G4Gm?p4BO=AEMPo!5T!cmogSVao}kfcp;~Q9CMr*WVuI*(ave$J%d^Ms3T^OwPi&Dh{G1=lkaE"
        ")h=|&bIu&zk~tE4f?6%)(F5=+O0VOAxpb2N2wp}ZfUyK@7XpfBi#&22MO6K0BqG-Vc}2_?1UpeF5Ta{mfEJcP(p>ZuY~nuc2"
        "0L>A4E436PE{sQLo9ItfB*z4HXJJ>|EZVSeP&OMnQ6B0=(Jva3rKUi^m7?BaD8`6m?u6z{z5$4CA!HCZA_>=z!Ttda@001BW"
        "Nkl<ZhYx;%t*U`y8euw^pw;Q3ck>2}iY;SjnkSsl6TP3J7hu<_sP{G`vTNo!I34Bd)ryegb`#y*O>FFJ;ZOh7zlYWc@M8J|g"
        "Gqq?FvP+k#5cs!TVb{Yyii*0@WTXiH<A$W%~npm4`Rk6#qiQO%Jl?Z=wj+*I6jXN_!-J7yP`9Rr6Gfd=9}(jn?VRrv;xM93C"
        "7E*jK<B1jm^Dn*mZWvT~u3j%-lI9%Y|qfD~+0TRj7@l8=l={{!Zuibh40<vgi3?AYej(mKCKCD-h_&aXmY~?2Sv%W)5u4J2&"
        "~yS4N90u;jqYE<DG_`JrsBRHb!->yZ>yGUCj2V{5+H)#7X2;ksIEU3Fcq$B^r;(KowD>(_eZxh~|^ovyW*{wmvS?P6TJG_RT"
        "nzS%+J$KAZS4;vx$I6$^qVVNYDIZKTDBe`b1%}unLH8{Lq6-6{dGiHF6Te80Jzp;5>5hOi3N2;4BH8(LF4CFoVJzh05eBGrp"
        "RIKzBGLush;Qssf@ZR^{LA_IhU1MN%CestfnJs-^rbdR%DNarn;30c!XAk8{4Gs%LRTK9tr3v%d0;fmExOM9$+RY})wkd1LW"
        "~YU~b6^@89zA#@VAMOeU&my!#4msS8|m2hhuj<IQ1!B;i}2v6n-y_zt3?aCX^WoPb3<e+Rn|W?NLV~GmW*hvB<4N2M5k4S#V"
        "HZPwmFjbV=TrqxU(hftO&!4(2)Z=6Es#b!Vlv>+>_kvX;^uc)2CN&$r{a@kmjfHbc`oQFYxi>FQD26s<k?<UEh}x{npMdTHQ"
        "_Dd;PwQq&exLhK^(dPTfZ18S2$0%GIWr6N{QHMHn5V+_TBK6yt(s;Kj=q@_m_xEtCXZFX8Cu4E_EDs=a~Et3O2h#{0PY&OgJ"
        "}!CO%6w)JOr$wH~jlMD+FMLI9@*#yqg!EEYDSF3E-u)TE+o*Rq9G7J(a66iW&XNop<Q!l~NIgU~Vo1q&jEQ=#51slCChNHf0"
        "h}UoAoD<d5keV?XZHkpgaNIfGc>8q}Z50!DijtN9%dtf3G$^c{EHFA7U@%<5iHZnR3z2T(&YN$b)@+Md-CeOzFF`X+;h$Uv1"
        "xZ1c7hRXYS5l<exshTm7qWAG$c5{d9Wsif<5U(5jx`zgV(FQ5xY!;&I(&)qvk_cR!OreIjD`UMUqiXnl<UMXqoEbBz14!}Op"
        "!z`?!0mXjY=-gHjDzEK7R(?G+~-0`2lit7X~q&Jb8|fKl)fkdYnnKDB&VTWXRs$uAG)9vngsd;_(uJS4N44aJ9tN9x($xKK%"
        "4=aQhy0OCeO9fXWn>VZzcZD60Y@&qYxqVc*ZQ@7D5ualtWwmbrJCi2vEW<6bCa>y%|`0z2{0Nv7Du1e@6y-E@d<GC(z3prle"
        "*o&#4Ip5kW)X2D7d7G6t23r%kR1Wt%Wu^`15*>SEHh+%{q{MPoa6oh%VJ|C>|WILVCgpDPk+8GPSOhzK)+Ytp2hYo_}LN+=U"
        "BFuDav^FrBOr<M;IK+Fe?4#<>1+7qtW~d}CjMWlp<jF%s1{VWzGsA|)aM=O{tFFK@8OZH2OqvCBrHp!`3Ed#Ee=JA@x)s^ZW"
        "TEMYWcN}3!?Abnp6fK*FjW(!f&tGBm_rWwyjN<5<BMY?iI1(#E_OFNn2#rzjV8!AMlY7Ihzghm#2f%W`j<b3>p6Jv#aB`hRm"
        "&CFmMu1OX4)~Hh>It?s~mMxxJrlD@zF76%K&boV?~<<yPce<DJz8DLKa_&THko*eLQ$_B;%E(jNSs+m8xvkx>ZK3nF7Bh!;7"
        "cLEY&3KAW7L3rUEY)@=M^BXuRUQJ60e*VTEY1KuJm9oxjBMfBY#57cbFBUA(r}#0C>VcA6qg=7LK;5Kp2;Dd)H`=d)d^Ng=G"
        "1OcY9nbgn3Bj>e}5hfi_#)z46L4lzFY48_$9`+Hk5MvDTVw{s0?Q9(d-1@jzNA?BVVW(wv{vg>43OPD#1m@wG+)NNBnn~de!"
        "*y`a={`lV_Djnlw@%d%PE5unp!pup)1eDn<L=bZW<S5z0!u7E#6j85PIN0lA?s-@`DW=1z^bc=rZNYO=oK9W*r=R>3&E7Tq@"
        "VyW4>4*P_(QJe;jYQjJR18d=DY9ZB*?gr&8Cuy8Jxr-y7X8~Y^e(kzp^Pw%k}2y4zYl80IO^oRxLCMQ3uM^&sFmwjjAl^j^!"
        "8#w3@A~G%!`o(k#Nui29f2$evV{C=x~{DnXj*x`ALG`mnuy*G%3jGz@#C7T{MYt%GX!!8EbUKT7<vGU|iKrUHvm(-1r2uaS3"
        "}}3;EX_t#x;7{rfjReyvf<ouR+ue60(+wV~jjXt%D64*6nn@xveg7^}sp$RHMys8GyP2AG;a4dE(;O^pf^xsRt#2r#?3T*c1"
        "jCX`i#j-`o-MsM%n_~cYZnf$u^T<gx=+8N5<&5D7cJ4JJ=g5FLS-}=4xVU`R$e)dGPtY)PmMc~WRb4+GSG3;<-&cg-s%vI{9"
        "IF>s-I+3-RdaJ?NKu{Rubb+LTggL6daK%_$3Xf3J@r$4R0!f(Q;NUi%JUztYN6%rEnwU&ItcWjQg2~j8uf=TCfbM8^`ULMmU"
        "9g5#=t&eC`Jv>b(Ui1`e1yIO-&qJ~Hdwmw=K)q;ig1}?HgplW3Tk>8R;-}Ys*8Mt_YxZup3gjAT@LVXym24ZW=*)LCl{wU?V"
        "riBL5FmqYyu?>TYGyFMYc(5e+INWn>ac?mE2#}HavXN2~8RRHMD1^7b3r4@zx*CMK8Y=r&DG^+y}8t<X&?9X9I{GGah)34o}"
        "g)m|%NrAK&`nzd_Wzi|YP+FdBRCl?v3xZtc%n1O#^4*xug6HigFqu?)1@YuMS|#2feD!Oqs6EUuh?{`%J+qupX=-ff&-Tu7V"
        "{ftdV;*rMhLl+H{N{@;H0b-erD8+h}r*F?9_>a>KFb9{1+fA-^l0j+6?pqF&;<zj)`cV9u0vCwm1Dn3+aBp^r2^WabBn2i^3"
        "n9Ii2Am{&ts&4f}Oj&Mp;ipBU+$1P&C37o{g<Q;E`HKZt@iM5qAUYG#jR}Q5&&tZRQY_^zLtRDvOhBE7QZYfr;Kv0baCPP}y"
        "6qb%Dh<?1TQGD2<rK6VZDG4umV!!2N8ry8_zM{9Y{{~vNZXjPNn$yWv;p#nRDpzETnyzGohfXCvhzb;9E%ISPZ}lo@GR&mAx"
        "})<!UpW@v~lyG2NWEPCNE&v5lkyZy{5y`nJ33CW+-eoOXKIBLn97@kLen7L3%yGof2uHNHNH9n6TSc0SZY3EsIe}=eU+l&`U"
        ";WXA{(uDN6AKdh80!FNd@ma3cjF3FKVxRuSxC5oKE!Iy>E^)ah|Emw9X<FUTnBw@X#gv#?+j>pQbC<5&tZx><ynE@%K!>Q!;"
        "l@FYjEc;q=EnisQ&X234jVOX{>V(MiR+pQ|zd*vF;<y5i~OPL2XagYX%97rT2xk&C+RW?v)x`=T(KIWnuQH!&5g|#Hw7K7f="
        "Oh$WTsM&S}LCE+G1}pQS<N{<%+5`cP6}u{&yGp5s{&<2H{WHu$y0HQ*yg4kph=c39XjMyygFqNnnaUIk197nml-f}2ii`?Pc"
        "7wwho1IPhx`T^z1UzX*d5&ADWC}}XXLm=O(ku#jN?-aJs#~`aDwZs^<jz%0ipnG5P0@+_?gxJeSFup*-9)ODpfl@swZeQnlC"
        "g5epBvK+bmmm@q-#o?RLbWt@1<OtMd+qv3PzrYk<z(MuxA*elEiQipWxBY{u-MIv0YZNzrijsBX$bXJs_fl1_l{VTO}zH7$?"
        "-OH<?<EgzwwpbIn5S9M0KOxaVJ?fhh{%Ia>7sHoF`xWD-lYwXr8-YdSW0u%Vlo3pt&TeACrN0~@^!=`svPLs`&kjRsoOznU8"
        "AwFdr||M2fn>G^m%ekfA{vN71%S_F)CNrlOD|Md-Q^;GO^+1TE&(QZ^QpN3$w#Br(Ji{-jp>$PAPRUDnppi@ZQqzg-v4Ya=u"
        "pstEIdj5pB0ZMfPwN?Xu>cdY1bho?My1pY3F`8w_LDye}SoljUyoI1UOxu!f6^k&Je7r10*(yticNOt4V@d`qkuKrF=Ual27"
        "N7(x6u6OkdH$xd%1u9XSMolhzLOV>4Ghs)tt~;4)<NlmP-CT|&mxRnNX9Pl#X^kMmvwh6$JylT^tw>ui0*2a>*}A^ovW+G3c"
        "E?`G2}OC{NFSH@Z;Bo+*NiNUuzB9)z>!*v2{U6?WU6`xY;qVV6N<CQUTX7#+{9*%gi!twW_j}@ID^9F^Z)++<1j#I>3yn6m;"
        "Qj@1wGH4bPuGkx9V1z+89j)|xh67si3zc<maJ!YVKLsA*0ao8^cW^!T(dF?3H~9AP@6%z|U|NXF>g<CzTc=<#C=2P5g+Pe#K"
        "$al~87-X+|v(LfFo=VvDvoS#Xg+Ti>G<G~OM^3kSCoS&TI@c9X<wHBsR7v~oQqPFnx@iP=v{`^#d9dq4gDM)8Gd1)n6$0~GW"
        "ibX9qCv_=DvD`ZnVt+#B+97m&EXQ*=6BmdIP+|>*gee_GlvEm*IHhyte&hI^I1!HI@7}$QYP}{Pd*;P5!i=VtV%flp{s|hr4"
        "z>@j!>*R)AZ?g78m*3uDPJ5Nqd%JDnVN+n%B7lQjS?H>c@Y#<lMa2g(v(S45c05?%390fa=GMs;t0%_I!r0VU1lBo!d7iHyU"
        "<D<RJZTIuD1|*o)|fbboy}|$BL4pGL9p$0Or|TE?T<MP$@UDxv_<R_=jKO<oF!t=S#GjKIV&=(5Gwlwp6JU|2d%#wa9$17*X"
        "axHC8B^8ETyhcJ_CG(+hm|`Bwr$U2!aERWQ$rC~e<>8OL}z=nD*Px7R=+?W15Yvt@<j!v&5Xo#NtbhH#}Ivux-_BB$QNFFt}"
        "ga`0B?TF%B1904^)+$?hCiV(CI>?_5V#HWdHPr42?if6<*<N>?6xIJ$#o2G^=j!@*q)``GKuyP#O1p}|{+{U}F{6MY`qfLC*"
        "L*Or^i>71?`0g1#{PlmsC!=E+#gz!HpT2x1CzFcRz|naho%S}KA01y($4hb}lR-A01#lLzAQD_>C2=>N%Ywwk%a<n-c+Ab!b"
        ";knk<zmK%^xgO0Mr)&i!Sn(@_|{$g?3X`B;np3LiZMd(1cM`X8mKjT6`jp(%z}{=vuVMGvkKu6XeW!RDQq)#%QUqpku$_`ak"
        "QPTLMh0q$x@IOg0+AHJ)tIugD69|R-(frSv(BHsaoeruVO>?8M?0s`6Y-nBwUh&@<^PO)9D<`<q}qwhr1JSm@m-m-sYz)Vlt"
        "X7184o2I2s8i4CsC<W}@q;mThQS4;Lev21;1?38q9S6f(SX_XgVa3QF!NR3;_x6iSRjx`MYNjJF_AS!VuC7LFJOSio{*tC5z"
        "@1&v|ZsxFHPL83D5E2wC<+bEizm=D4^iO_TOwzr`1G*$pSX~l=g+)T81OcRK;B92CV%vT=ne)~SY|3Cad;)Nn-j>Ds8XjEEg"
        "wKs7*4)E~h1wyNh*3J9aHg!Ds)nDPwS8rfB^KpE5BASmzqk}l~P*60{`S4W60<zs|NyHI}d;9zQI2<Lo{`U9r@YxBLu7g!FL"
        "&>zHC}Y2LvC{B&A3emIAN&!j?JWTolLz+MuYM{}*CL^*<35stiIg308f%Cm$y7ucxntaiRN0g{=3gg5kVi)QshS1YZM9Gso}"
        "xr7hwovlS;bzfEMfB$+ApT8)&ZA=c$A7GQ>X6GPf=SH5R5M18Vdwu?-d;AMj6_440ZMr@XoN?v*0asiF}cWnFzvsGctzL6H2"
        "Wj2~)`-T`4Ivn~>P5AVR1;nartqp<tabi4>a7!)FEm^S}Mypf?>n9(*h&r!+R86w5%t1r!#y+#plz@3o*Rx$BJ*h=pU~$&0x"
        "Z(8ItL=Na!EW}F7|0FRy@q0+L2t8{C>f|rLW{_8J(0^@8&bQ`R)fvx>*Z13)%5jAjh@e*2%@Y`HUP}TDe*mB^=&wwLyv&@kw"
        "q;s2*Srv=?U)XAXz(U!8y9`mcs+gXQp+zbZ-$%VvK@j<QM&^p3QHH^@yOE<<cwNXC%h5tPeu3ju79Tn5HO=Fd`13F3S&?jxF"
        "~gGCqe{wxou4=Uy32L70AZJ!9k6wQboI3s*{`9mEX39tv9;dns!MV`(q!SqKVOYox;mn~T6A3<jjoHtZx)B^_d({Ea&1E<ED"
        "Zh5R)VOO=SZfvmlGLw4@EYkFsPx3_doc3eE1iCjsiJ-av;q|@M|vHRSnzK@0r)KWLHE+^yRb9pcw`9FQ%9;$-u1PVlc#bGKX"
        "clGEFEbJTNLS9CqzHB1fP`Y)<{6ZDX_3!L&F-$x6_uHe`aub^qR-n;7*6`112FrQ<_jF%x2b`Rm`}`p!1$ohlwbehhaR;qI&"
        "V@%;D#;cSVp=^>acpp@z8HK7whWU8<X$|@q+CztU8N=EEXgfyn+K@|tCpr&{~6$_}FWz-3#4m`{!bA)p6u8DC_<9?9FIPH(+"
        "S#{kdrpqN9*B3$rjbTJWsg@>CZgv#?VTQ1fBCY7KH|m%zXV6!+7{;j0ERhAud`{wkh`H(a<@vA;y6x$pRA5?V`FV0WxU<v5c"
        "sxYB^yHe-5J@t>>qUYcVi7kOo=FkL>6hplgH-fn&rYZKJ;O$Q`4Waw1n=}BlhK3Fh3nCNOE_gJT>$3g`DA#^&au05g2lwgfB"
        "&nWfVr2uyDhm<zWnlY*+|=+nuv$z(*@#{gGw!rVhLjhu0O%!XBW`RQUhbk1+J)~)!D#jUp$9bv5{yuaQogpfxaI8_Cu6a2iH"
        "4gr0y6tTiIzUuBtFy!DqlNNyLR1F;8Ggfb-{HVKtBO#_#`2s8$79u^=umibur_FI_OnJoy?B%Z;9+6x#1uL~y<?QeHX1v+~H"
        "x5+x}h;rK@3#!Y~XhuPp9I-_+ggFZY=93Q4;;lXF0Aq-r6=iB%3<%0)U&R?S0tw=lAuISj^+l5su!7A0^EK_{>@K9WJFP~pX"
        "$HFor93GD0I@I#f6yd-sGovm>t=2)YXh7FE;)>+N+pJr-e`g1`4z5d}>(cX4F)Yk4#^|4(U~{*FYwZ@|*$7XDKZEOYv{!?!b"
        "`gv{98bPPv)6@XG{u>v$f${91{xYTX37NM$LmQPRmRhWo}Z4@G)5)!(1<6fuO_gR1R4<o1q-Qgq1b&ZKn+*WRx26ZGVMNN%v"
        "FIQOAtH>3pOs2)Ljj!4G40qg@|!gUo>dcsW2IWMw7L!gEuzcqebQ#7kz&TXEA|7vjuSg)m&3|JX#7=GxU5Up^ILtg!>1(sA?"
        "%Re;}d965}HofC1qPfNn#zDHJbDUMP1L7H%rzpm=&#4U{cL_9Up(%d#=?f9n%D7fyaY&+*|qo{aN3uH=}Rg(eLEnxf0eY!Qb"
        "Dsi!NK(5}_c-tNMz*>I*8$ch=3F2(sK6eGZRzQp;=MYX<<O7B42iNF5`KSDG+7n6lxpy+}xXc*2GFf~;GuV-h^F&Qsln3@1y"
        "yG(pw{v@?uwI1{~zy4GBq)soF0xV=9o~j0(oX+rG>pGa2TCnTrwl{HoGDX3gVSA$^pCh9q(U}6}mf$Y(bPV1n9Hz75b~)lw_"
        "#E;OMALu<HBAvMW|)5U0O7M2=oK||3>_V=2`NF1ioiqZ)@I%)@h)+qNC(+=QdmhodgB7P(jpW}k!TIo=>WQOA%~*l7jrovPQ"
        "3~2S_QA(yo=aLaQN9vL`%8{2`r6J%yJDKU4L|<hK`4q&tHfhg?iX_vxR!C0#hsE-o3Y=lm|EuA48#jr;uUdg*X~61-qgv3f_"
        "M06;w+RhUe#^nPQQ2d@;eoElB5)T01V-?C2${0v<g(meaplsNnhYB}NxB+<mo;Y9kfldwXjO%jZv}C^O5}*Rs53uZhNHKDMQ"
        "$o|qUGdvk9g|8940TR4B?@if=6*d^GS4L9)R-$$O{jxirO$cz-@lL4B{#SC(tCkuE%Sa4j=wKvT>>AWU136OWkO=?~6<cHby"
        "Z)A}r;s8~XA_^Rr(a}nI1jl;pF01*+u1A9FqH0au=X<_N@c-s(4WwRo#ja|}zR4+D>%^`WTI+)En>@0snystF*!q25H5EvZx"
        "K8cl@4V{rXGu9>-+X;Z@_k06b4buXevY61<rMC;FGefMAP6Z}E=B$nh4X!Vvs?GOBGkZQLdds<?$#!zixDP+IZAd-5DFBIpP"
        "rl}h?q2y7sXr~*s1bdnr|QnGhPGgP8YMKj3S%$hIEW(lPO-gxhD;d1_8nCwm_$;8}pV4(g67G2k)a>Y2c&ZehzJwp<8caI&m"
        ";Qzd*ZQ7raNtu2+`Gfj3_H5~sw`sxzPF`IXcq^03PU3DppGDdP%hxYObSYNm};Eh3&dl7zsupjI={s8=u@USPajVtenJbbX2"
        "E3IoRIMZ!bt?QTQ8lt4Xt^cB1$L~E;s#<fj2h(w}b^6MMiBSLv5h+g6vO(%R9=hOjqw#MWH@<3ZC!eT>w72(;7r=o?eR1Gmj"
        "-nz9fO{$}#7x`Lh+xYOqPq3H*o4pncy&{bV{(K5rf)D@Z|HQ&~;Vc6oG!#iwCOC~<GA>MfBP<TsRhEun2t0Xwh$qPlOvWy5-"
        "P*thAAEo>zWgkwNY^S*HHs2lSS30nnC;|Bpl;J@pxdh=N+@ofN@cmXe@)zQX=b3_-G^1WiE_h6r}rufF6sYYVY`%Jd9lKZ#h"
        "Xz;-EL!hi%gF?!oo<hzx);9jDfIiyu?QuE~RK9UV*t@A@wR8Rpx`ofASpX3I`To6q2%&!wn?Ni!`3@3VAUmx-z=JQU<n0C?o"
        "+2Y_XDZ9k30}#eOEU>%q{0s*Ytmh++d)d5UE)L5w9*&4o`}I)Q;j9jAjCj$TY~cr?ScVgp&iC>dZpa%7ZCVPL1zMXOmBho?O"
        "J8M_^TuJJqKS%;MD1Qm8T5uwb=dl6%Nyc9=bx-bz86ztXy@Z#ht&W{fTmb<-ufO?~f`SdwX&c<j}-i1*rh%P26q@V<xBjZF("
        "pl3YQ@<CxxD^G11QavwVl_)_ab<q&^n8W#l1XhQz^Oz-M(5dSx1gNMC7>;2n5kd)vRV9#~LDy{K@_S@F(qK42K{KVh#8VzrU"
        "AkQ<$7dl$oB4QSt)o~a3hM2)JV+5YH`47x522f)pyil_qFE8M2jgt&?Gm;&N@!OMSn*7P)d5B|MOcRUm{K)u=$0w*OB}3JYY"
        "nWz2s#ZAQO*ydD4rcswp{sljG^LqV(EBz^yoR}u8($i3)30HtZi{3Q7B9JAP+LDFhR5k1s|d`EEIGdrA`yots0iGhkyL-KO%"
        "Ccc>n%=?CfvDnbVc!AXHRXjW#Nq*CcW!_Ll--ee&cP_OBnH*WJeB2aiN|$Zi%lYw8(ntBfRZ@#J!Z(5SaC7#yM2=)%b?RJU("
        "p&*`HdjxbxEAPNYUtD{`ogx0!^S!!Y65L8-(r5CYx>vfzz`VCsu2AYi?7NLSAzb}6d#jZm&nV3NY1?lSK)=>m5WMMf3i5fjs"
        "p{5C((F89(`xK?)m$+4_piHe(0a&^oDs@YOxOw8GSwSJYN+J9<g6(A}XDSkvd59hmOrR_%AYGv_9zb7CWDOe52e_C|P^?$6a"
        "cf)R*v|TA7*7~~mcp62C>aFc>f-jZR0AcB?N+gHzn1O-8(SOL+USb&>e|*mZoamQbN?f(H0H~egn<?!!qjKxWrnhrqEjI$UB"
        "%ICjuk8<sgCj37Y&&rAWc5U?BGXYN?CadbX9?2r(%$rQdG!-*&yCTg{7IebN@cPcnP~!!rWhC;!Lo2(1YD53Dd|==-5ldQRl"
        "_P@>Im3OcM>qIK*&B92qrq5p_Y_RG0w3bq-j}7AR>ZY~+IEWD%ga$}>L2g<0UlgjuruF%oaV@gVamb8V>{cUiDq>c;Z%8n-L"
        "rd3eZWv|Y|TWKcX)EGSu^uJxPZ{j~_6(gYR^YZv5tl(~Mbzur~qK41KNTs!!@UF|Hb3$3dfv8&p#b%$>4^jwb!rN;b*c8sqz"
        "mV$<pe3-jF_U9Y9{91pUL{sEu2TokzFA=Pkm)%MWC|U@h!lW+yvTL|TbF8oJy8D+GkldpTEJhwaI{htg7t~s1={%OqD!w>-4"
        "A-L|-GEwB1th$=(Lh#+5qJwU+ig^OTT=8^D^-+4Vq>9FDoY1TNy<1oJ;G#kfoi3MN~tPq7dut&zV#L=h5;QaUb%K1v&md?YA"
        "Hv#xwnT0FJ8jb3{D8)N6gHnAuN&X<c(%WI%S8E3!_*<!uu~)Q7jmut7R)dkTncoCq#X~yC{a9#VBel<`>9f6<UFX8lZ6+!3("
        "4oWsGQ-D%je-De?yXf5TMZ1ip0HOPwk_RxU;X4-cPVqtcM?KTZRfrHUk(lxtPg+?5z`81q3ETi~ZK%m6{aY*ssee$yEJ<1=j"
        "THBoQWVOq>q*3qlgVV4RR4s(z@$Czmv2#$l_BlqqoOyT%T+}XK~7e^C#i<uz9ic5!rV-NLO2YSI0XJQuRp~Qqr(xLX?(=QQ+"
        "2|A4qdfguG-noTOKK&_ryA5<U_wmK&53vlUc=gsk)S8JW&(Gxn-n(%Ni5jBYtxHB#t=hsXue>2|a_*+MeeZ27wO27+s0e%o@"
        "o0tRG!oi(;sUFAf~Df2xxFdYQ5xNp;!L27B+RpO!?mK!cC}UzqJA8Cl6}P;fLfjsJ3mrz_Y4!b001BWNkl<Ztvh5n>{W8u*i"
        "yc9T?#~!@i>eR5*Y(q&MfXoxOPws9hj>n%IXw)9neD^O6DU>Cos!8KK|7|;GK8glX>xc`~o-kH&ImQc=VWY6gJ{m!E_c&c<^"
        "a|BDt20ja?ia4Ma@Ig&+(S6m?q`QtEF`PA*WcR%O)18T@2Cm4C-gmW~*Xqexk%*&t1rT<>EvdMO<hjx@*PLom;Yi2z2yf=bf"
        "{Pq#^kl3BoJyM!bdLtV9C(j~<B7<R^}1z~rQH;-t$ia7&|%_C*S+X=<QL1X2jT8Lm2m_opHU6oiJcG-v-i4mh=8_*&RI?3_M"
        "CE-3@$w`Q~3v%4p0rS03I!Lv;g<7>N)^O_Q%C;p7rkg}kfEEk7l+rN^+>mYXs^|j9TT0bf9CRw(hAgZZVs91^F4$&QvD58fv"
        "q?B*Aclroqas~8np3E&VNqGBRAH33sAXc4rU0C9R~F`3N|-A3Fp6;d*d0#I3~FkK8+A&Co*xQ@yGdZKT^1-PjUja0(F#xF0o"
        "|*96e3#0sC3FGw`<5o$2cDjVEDk+P6t+{A{$ZQ67<M17_U=7x^C&&1<Kt4^g<%KqlaHUz|J*xpMAU>x_Iw9e<(rJ!?WiYjE`"
        "VyRrEHyc>3@;QbMsZ1J93-u=Cz`5th5y-Pl7~(x7+?j2?#Y!EoIUI=j~~*Bf$j?{%-ESTr%6_R&-tIGm)|+AibP?mfiA8Rn$"
        "R$0}6Lr1F-6aLLlRfS3X!**xg(B^!)oSt=dzjscv+Q!#<;@9d$Fj`J~A7(r8OaxbTIPZ9=bt5=F-Ic2f{^Jg$)PHsSFYXXxv"
        "4Ta8wv1rqn@%PSa@8Hk>@-NWa>f(B5AHVwhU*h=TQyet61cF^_ROM@Uk&n4Ela08u(MGqkA@}bmpZ`YI9*)R&H?HB8`@0z73"
        "#3Mf>0|}hrG_(-cr30NH}<=@z2A^Ly|Y0q<H=MZ9Ftws44DYodHT<}huMl9r<~bUZ5#O3+dEj!r&ul+-n>NUXSi{&jg_k*$$"
        "EHi?>(f7i?iW5rasdb+VCA;z?>ZE@9bSiy~+IC3yF(jKs03mEMnayJGOM$Dzc$#1rsK<eqoHdU4`RKvDe#y62{O|V0eBZrYB"
        "AsB$S-oLrK^mU0==RHFAb!2b=w361mwW=b?qb*St%<E@all&Q&2jyLXnw*d+Fz@%4y~8(xvl*(myYeD_U3K3`lLu6B^th5$Z"
        "0EXc@`S{G#N*Sd=)%)T)Ex*+4flWy1L`15yNzx;b#yBn`E)A-+6JQ2*iwv0&;rWB;38YBfoi)DTdE>TOYq%5O|tfpe&alBo?"
        "wR`trR2s1BO<`9BekAXW2UD7GsMF^4&3IU*+fe53z`XCEm~bl6hgm9MGMK@cI=FlPHMDCDEN3Sic%Z1-=xwxd<6sY?=|HAp9"
        "Lu}pWcn^rJC8Es_r@ZI(t~RUJ$&-fZzb}N_sV$6IHcc5oZA2N@BRadgq%Bb8S%gW-aD8&KKipc-q^d2O0$ONC&xG&3~7o+r_"
        "++~dYV7>_pd?85*)rb65wj+M~Hns4|yS05UCU+z+!=?FBen9p$przP%E>;6vACBG1VrpI5ny_b6q5h{9=mkMjh{b|9z1cu;@"
        "{fG7PnVMyZ6NqT}I{r`Wr79Xp*}!~wMzMYwa9jwXEc;TNdZnmF&1<R4=)b<k*bQ79TPs7+tRBFze;SPl#IP6OMUJ(*%Xe)uJ"
        "PZ;03L-$BJTkhRL_v>MVdI6fI+GIk^|z20b}RJAd8hj{Sm$D;jXN1es6I*;Q&>vs3xFJic}g}5r1k=N~%B!b}Vcq&zJ-E8AO"
        "{_p=0?M4;<*Z=*0U=|$Vw_gtM<yTKoD{VlJL$u2b$W-vdAAB3{fABs!y%r|(KAt^$An_-ix-E8pt!Tjwi`d?O1H(m%l5Iner"
        "l=K`_`TP5P=N#I;sqKd8?|af0BVF$a`Rkx5yle-QK(4Jb{II~x|)T+-S<C$QtcqrOf14!1ph3!Xz}GKokD$rZ3XE-|D^~~nH"
        "9(kJO!qz!C;G?qU<z8(^z3OeU5_r93684)qM;zJi}IPg>du|&!2pPRWwJrq~q=@2O^@LjfVL3FMcI1C9E_!vjqJU7e_B=I5}"
        "aO{2ap(M+><vo)%g~(S@l*?1P{sQl2O?5wx@VFj>^lMHv$`JCo;{ND)F~DMH@9eiJ9>6TCP%hZB;{9f_#1KOTr<&+(}1V_cG"
        "ket(I<kPgid7sIKvSC^gx7-c9{1M}FxGBJ@DEu=;TrCJ*$(?F5<k;p+e_0jOBXe>wAWZckd1VdwxY9fKEbj}6d5}ucjocNF^"
        "JZ;nR&(*w0(XlQ16>3`eJ#%cykq%F31nzPFCc=Ry@QbrE$%^EEV;4hofB^-Ris-}`%1Kvc$<jp!U{|Yh(qSwTouMZ4%B%vS`"
        "4IOGw(!08?#l?81ugHVFfAg8Gf<l>1ayn|6>5!0eP$uVZfPovu7&HuunjaxjMp{HLq}}oUKqm-6JZMlX#rNbi9|IKCJGY4eM"
        "Azyvt&RyE$l@|hoiZ(f%48K`pyJtmf+~{i7XtQdL4IPxsB;)j?<GNmQI4>vk7dg1%=}7uU?><6mYXq$MEP&jE5t9^57}@K>^"
        "!ud>^+z_}A#({tg17C;SLjyu#}ACCUu$HY-?!8jPJc(Ru9$NE_GSMg<r~6<tDw6AdTBDfF_5SMIzbV%c7I16HAg&`G4YTlj$"
        "4*u(-Ql-dW#sy)E&A~hS(D_tZg!3~LYu;B6JYt*pH6s*D+Wd_d|S1{t41h|)GkAUH0v?~SJC17)-hS|7}dZi4Nd^JB1;kb0M"
        "Sp?8*Q!FCZH7tt-e0umCPtT6w1`#^#4K%A=1kMVR!4l3i!o|@D7D|Yw5&DnLVE78^g)%ZPLt#|_9FAUAVvwPAod+O})du4+&"
        "L>P^(9vkOaC&x*Kl<Sx!O@?>#aIdk*NcU%6_POS=vdBUG#fg~rA*QU7GZ_~vq+iqm=X6Ovr1Wm^7uAtNp)0g-rFf!jRH2>6>"
        ";xU+r_36!#Vi9oiFE@Iv(!4@*18!d4m4%9IxEGg=^c_5C<tDFA<F?r3)u#LjivBFi<EM2*V6Xn8}zJu>v(Nh=$HeigF({RSg"
        "Vhs!~9|B9Z@+%+C#4r7?$xiWuH1mx=JO#;6x|Ua13>Gc7k!B4IA|Wr8T6wo}5pe^=13c#=a&rXUW;qEp1-#_Pzu&0KrN;xE@"
        "((Va=u4ISC*&}_yut$)!Nu<l~53#D~;jm7m^gS8$>t~p{~e+)HcDWd_2Ya(Er5)C>e^O2)Z1|=Pwq6f$g3i&8fs<a#dq$ucY"
        "bn*6X4eszvI`V2!7uPk7FH0W83M#fb%zK3J?{Y`Ej-@1v=rEf-{Pxo?@bc*kxN}Di_DP&UlM$YQVnM@-SRjshX)?-EaqW5Y1"
        "Q&;WU{%1)YX_K&2yz}_I_~3*H}7FO9%8fCMyFdxs*v562^z^RH_*Shz-)Yhci(<p3Pu)Ml={$cLU{P$$pGhrg*YcqPX{<U=}"
        "UKLduvAwe8Y=A`WNRoIX{I}qodP9OjAwd2nTK9PB2{zMc>xj>E$w;R!2}rgvE0IzHx93tCfrSVhF=zG}$RMgZo#&AqAq92ir"
        "D;S4ua%Qm_T9<A(+K&I*=V#MZ_JicCP6T_CL#5Ss~Z+}{^CGi#ZOt-~FSv6{PR8C8^04U@w@N_q`2YVcAX;4M6S@B+&jO#~U"
        "dDf6p!XsHQr?hBQGMRK>($@6E)wOr6t)WXf{H!$v>NvhC$@7zVon6%{_``53bUTxv?&mY4mR^hl2#>Ce+OH>+Vl*>BY$qc5D"
        "`XkZ*7R&WI8jYq@h@5-#1}BA_W5!hyV5?h3;%mq}1z&vf5GR9Y7!4OtTfokZ0<Q1<Ax@v1VQ_weZ@t#Tjol4ov4g|sQ+UM;U"
        "p{#uG_N<_yd%1SFF*SnTi0I4{nu_wVmdcX9ZP5&|HTt%$pW?#p=g+>+NSV&7LF?qgtUHFp=eKZLR;C<N{Kiiqsx-NWA~#VsD"
        "nTd2$ynxndA#=>k@U5cffLLI7fg~`DY=6#3NXV4?Xjs1q<BhC|J%YFn1BtWUyKyb`4lYj5{~?@VtMF!{^WN3Wf8AE}_+t8{)"
        "%X{RSJGy9i@OhnUEcifF5%@RDlHE)p4O)ZhqWg_{oB2)Rw19WI{!I9?<ZE=lXs5vbLhFfBt)eufF04aV@oOe%eH;0j=(LLed"
        "K6cg_6@8Y6=jwwNUmAd2!QYTj_>##~S3B%Q>gVLMOtTxnGL*nZQxX4EVYBef#*#+}q!-X02Q40sCWE0ddN4D~j&?TeF6eGXB"
        "1)3ycB;vH=@r-%}RY0=q1`6BPtj|_4wJPj<<k|)bex;?K6;P!3G74ppXY2*<1&)=8XW+lf;!uL=B?jv<^qjh~-wh2?m~_A-5"
        "ey|n5-hQpj6`6nS{x;=1cM=NTo&W(deM2Sq|hw`mZ^!RU^bu2+S_P1q}xE27aeEJ)+FCYip?;RlO*lkDGd#Dukq|lcP7U+)K"
        "f9#K+U_4X1RpcMjKYMhLJxNdwf~7aD8JJH#T;WEMt86@dGU8ET-uK3UGeJjarAHl+cKLq{DOk;;;T%i19aX-9~Bm4)pE&Se1"
        "Jy);DnQmWgt&i|J>7jf=%8PEH;4$A>T%8aCSRprKX~vg;P6&<Yk>t$pmj@dNm2gwvys@s~gO37VZPZ0?NED<43!Du@eQ4+=2"
        "5x3EzwVJZUs43QEGoH$F!^U4h~d`8Q4TTb#6)2oQYxKmO?%+H_W(Su*W`Rb=wy!-;aW*zG8HhP^~=xlAGX7DgG$9OT4`-9hu"
        "_tC;%;bJ<#a6HG1*IrX4L|a>>@E5*hScZ!TvE;duCSOG2F||EK(N19MI^sAtkjP=cVJD85o&u_kwv0PCE}d}vYAWK)qVB4eW"
        "O#Xch;}W7lCq%6(=F0e$BP%tz%0s$<mJg6Cub+PxxXbRbb#G&nq2rXsyyDp@*})rwZiS!c5!`|95!}qVoZl~9Gxz3K8R&~;O"
        "8WmSTAarWJ~<T$3MmE-5c1pI0BubQLbY?Ucz&@=FzFf5n?XX;Mb!;g-)-O#U~RlQgX$BLPE_bgUbt|jTOhCl0vo`LS8vpWP$"
        "?c_##fHUYGBh^M>4D!{>(2<%))fBAw#W!;!=7*Ig+_1mz``9H#iOWR&sas3+xf!DovrGm8awrt{fF{&lHEW}&q%tiJA4U9Ok"
        ">9@Znrb%%?E*xEJ8u7k(~E|C`N(O+IqU78ZExGL9OytVNE>L_)sJ-hll+e-5P<r6Y<R)Hn}ZFWBM|Ms=6ZvA4R$<b{}J)Mer"
        "XGadIbR>$yT?)ip|H&?2l#r%R4WN&5nT*Q}j<ZA@^7|U+8m6*^vy)?SFxIOU-hAUe_OI=s)+kFl$Y46eY&L~UHYfqvnjs<F1"
        "ZPi%1Gs*IMx%xC%*C(%{#S@sD%#zi0N6=ZP*oGnHj^DZET&I!c5;fH%`VQ4pUL-F={E7vr@xVOlGFY<zV*HDvCl1?X&$I3A3"
        "E<35eCPi(<F4*HZ%-JCm2sp@Y?;GI6FVVw{PFaY%-Sngkw+&{#U9Y`PMO^#LRrwEcCWEu+eD2A`IGJ;$(V`xj#kspohC}-$t"
        "cb!Nu`VrcLwN7&du_?XI9Vv@pX?Z4>267tb6APfkx|?O4oMXQ)VHQjzEarEyTD=~E)x(kK>wC9_{mLd9zpcus)D)RC`KDkTE"
        "trnbA<Y>ScV<BxwUvKAhS2wkRzmqr=SU!YbgOUerqF=$L98mZW9XxQx4v9PUN6w0wxvO>5FrM>s9cfW;apC936e~6#|^cQdw"
        "5AA~kRIaILY;^GIjrZ`I>=!uo9;4GChb+PAaDZo17qMA}8(FfEMhe|V1d}H4odkwOmknJ`GZ=}2VmcScq>(ZZwFp#7=vK?ZP"
        "YN6tF*QkaJ4JNzg_2ds2Z7x+eiq)iqrnhSQbDb`3#*U`>x$nKZ&-~aelA4fs3a(XG#}y;s7q3yB{7QBq!j{Ks*hqi1HutbUm"
        "Rl<UO;PEFpUC~m4eB9CQcG@rPexlae9i$+{bL{h<KVs$apdm4Gsm!fxnW%Lt*ik1yYpciw9fV8B)^rxj}?^R;6LEJ4DDO;0p"
        "plL$}kw`S}?PBg3tmw{UTh+rgX7TR1)KLxl$4%izrCaxIvH$y0XZ7vL^aIk9PKRqXj3t#OFEvvC7455%RL$c&qSx+B`3lA^&"
        "jnQI7C3lvsPQBvk8DMJ*aW9V5Q6@3XknLsVDE5^^33-0rUn!(nEuPx}Z{j6Bv<vK92t6vsSZ2Qt7!wpA}7GxbserQny;G!WT"
        "R>971UKV7$cIk4N>r&)9;l_8Fyl_=6NJ>6Wy_$}l-WD3Qy1WlMXJxc}IV$GYkfN}VzefULb8#{GG1SbkXf$MT=O~0fOD>Ld%"
        "lgz!R2zuGSVWxEtr0-W(JgTyOdlX!o?}kBme#;zb|DOs|A#}IKYNM8!{-<chq%`109&a*e-$^w!NxVbJh}k$cY3{D#I}a>^E"
        "raa2$h3fC@e&%u`(TOm}T^Oy_`+AO5~uzp9M#JET+nJ4gF~>Ng6H9Mt|nPDyf3(;HjIVCfzCtocVlE#&|Ttdmr3KxzT~cC=}"
        ")>S_)JK!53?=q<gK1A%i#zc5zv3@P0NGRYr(|qi14%*{+rm`wL8-K0vtgP*p-~>MMlx8iv#hCW&k)?TU@9RzqOaF|~`8iu^3"
        "RG{s^(L4UTycs7?ftAOJwi5g=kB*De`07WCmS5UXdO`F$Ux~i9(I<r^VX$bv5=-tgyH6Q<IOrR(rPN>(LBFJJiTTKx=b93Z~"
        "?&RzOH(z@Tx;el+dMR#03f?P~44EEd7Vw}zr&tA(nFgg0%HfKg2|8PyMI?Hza>bC$N8T$8w_nkjPFA0nVL0*O1WY~PL6rAi?"
        "&@7Rd@d4<S96S#1-iP1>G>STXQ#5zlbIyp;*z~e-dkQUNhfKQ$Y_+6Pi|r1+>x<Wk#rlSC$$!&UykP1MT*o7YhBot(cM~fzb"
        ";tT`p&B#FNGWr(wAMNbs@9vU~x1Ut;l%d*#9z|T%iAJ1W%s1$<IOew{*8I3!t?#lGldMEdT%2Q1W#V$7goU7`yuQ*Wb(4<zo"
        "Hb*Lt{hQTEM3Z2htS<ht=1Aw`Wr?yCZ(Zl3kI){p&vy;z8r$~FAnzxY@9^Z)dp<@@01TgJ3REtCz3<ue%c?lC%Rj`4gf@0sS"
        ")?Y$igM<duB8{MrEPR@?7xmUx+Ru^x)`<mcc$n%`c#=_O&Sg+D(z_3cPS2wF0q9t3*2}*V3AT^`WCE#H|mysPKm1ykP>~7-O"
        "qlcIcC#aV!4ElYUgpB%Q>0}<By+jbXXw*s)lHDH;@$&Fc4y43MFyf2ylPqzOrDU=xsFaJieti?S_S>@d?_PULbXPz8(I4RW<"
        "uU5j1|EL?mAE?nMSw}4$e~EgI4t3t6$=&{Gg*eJZ6Q`GFf!o!<`#@pLES1r&lF7O3tDIdM<U_wOopjcgzNY6^em5uQVrO88L"
        "6qt^n%ZJqd~{A3O8a>Pa@Zo0q#z?ko}bhDz#w23w)F+rqnd^g@b0Rg7(IybTDt-x`i-&j`NF!6vU3_!mxCdYh@YNm%AO5n{C"
        "m3(hyYa_m5Gnm9Pkk=#S=dDk@|F48=vqHnAE##L43`_zOCaQf%G0jhk=W!-p?E#BZK{1;@3Z87Z#a=)txNh$9#EdKI@f4v<v"
        "47=H8x=B|tX_OnOWYE-dRZ{SzI`~*w)W4!h44`8+&)Qdi}*n_rONPZwevRIj@QZ%UPC~@RPmJ=V;Gy)Po&)1?ZLq>EYs!#Ci"
        "pZ^@jjRoG{Ie<ou(PAobD<U!%fxqamFJoDA3<hV})Hj(*40W}D0S899K;jP&x@R~({1ml{g0$R$zw!~y7MPLSay}6DnqnB3E"
        "kb<!+lP|)PBR4EkVU<W^9!B`5}A2(q(=iMH*@L8Fh{LG=GgoaBFK;9jDW5F2noTvi7yLKqg}<_J2z0P>p~(vxVeXNnHo9+w{"
        "E_Mzxm0}P_`=KzI^iNnVeyxjAF+cPF|it(TdpHyCEl@lM_<^U2OJtaqG_8&^BJh%51~58(4-J+~q=W16t}4=Z98TN9s+Wrz0"
        "5g07le@olan7OQhjQEXpj3xQOKf*F0pKi!B`{@?N4yj3VrSana-=$%2UgZoQatJb6`U%TqKp_uXz=#+$-PD%mpD@O51ZC`JZ"
        "_Tt)tWUik?%lfwDh&IWdRT@<nvv_h^;AwP&CD#^1W#FoxT8VneXMEGridObTY7$w-89JPGhnPndO=L3XUh9*>5NG>ieP_8s#"
        "LYI>mQ&gy%Vh4c*vus{U3ZE|0$QOw~>-sjDriGwX69;cJa`5!ihiEmLuoD9p&(5*g*g&nY!uiDjt5p%#yE}py`SsuZ4SV{iG"
        "CQraf$e4s1`3!`PXrq^Ex*UOurf!^CucbTI;AG|Uws4G-T@qii4?kww-!D#M^)6?+t`U-MUmN&5zsE!f<YlVL|0Qu6-d$mb1"
        "wpnrpOP9G=WgKyYf+3#W0I0jA)4)H5HjZL)CXM>p#QepZ!+^gCpG8?PAj|;0N!$iAQ>rbB-=f1e83TRS{-1@#N7o%YZ+t87}"
        "%`Oc&%06(r)N^#AhpX0ei_=atxrJu)M5U+%utUe(o`nru>Riqt}Jq!Hxt*oFa(#sdL{4U9cw7={P%>%j1n;aA&l0z406zsz`"
        "m!E6$>P?Wg!LUvcz+I9Cm_sqzQjEszkG|m?p#mf@q1TN~<UGhd`M*RQxo$oBRD?#8{F;8c6nh0~8Ou>j4RBI*{c7hpgHy8-c"
        "5h#Ti%jSTKEW7_XTVP4ENPXp8%aXul7S$9;jD}-;bomMTtr7m=fAa_UbksqT3}tQE-726pj4(PHB2H+lW8(CZV@;y(Y#d|Zj"
        "HM$X1^4f5rkgcF8Dn(1v<8`@+mEn!L<3q|3b@Ys7`{J;qQ=rJ$QW%JQU?IbrK%5T_4;yOk<%g`iYoPcDZ)ffj@(l+CP)z~X@"
        "$taWmhQt&2&AwUW~}+%iqoJ$?LqUtk_|JM4J?T?{yy6_20`1n9TT98mepAm3(AHAAe6!s%7y<bTQ>jrR4ktk@h7AP9lev#pH"
        "FdPd1+9&t-*UR={ON)T<&<n!5DwXUBP6IPm&;WWSerpo!Q)#<<IdFcX6<jmG~PI(Gd*gi+V=+2hY~adws}MQOCl_d{QZ0rg-"
        "sKrXh$M=M`4P_0)m@o5XhEY}vS@&aG_`hC3jrFZfC<rg?UK7!@yP)!AvYoSa8e#qQPTGBA>#F6}H@)V=MMEm>{dCNw-KNNL6"
        "qvhzW#q0R&>_Regd989?Y_)nQ<qhQA9PZz{g@SA0z4vbkinO+|g>U@kH;{;7s*1}_4~FeXt}`bJTpwq?FAeSH#u|2ax3RU+M"
        "9zqWuTFH3=@HvEck%4mb4drG9TY>itr>xZnTXDEjx821rparBV|tpeYFMpSVb65<iH`zN<>3f+tf1uNp_a-Rw7VGi1EI5&S6"
        "46&LtM042z(!foQ+bUjL@Isyw^gnGejX*6m*Xfj4fIc^+tmJu}F)RxzK!u!zuEHiz!jOF_Qsk98DkAnfN%8hZiqKc=Ck2v^C"
        "t^-4c|LD%RU~Z(;A~7#$+pIvWaI_|T-l;N<cc!&x4fsX(p)O>^LPM+mwdOcP)>0&JB5oq4RR-^R|}U&cpQeGD(hc=X~6>{b<"
        "27>A<Hgj-Omu0k``&`Jtu?!FJDKgPuuPjTg?V<r{_To_OG9-}cEqGpWYuppUxvZ$Lxl6b>15Gzqo$~l-ThLBuYSaAfZBvX;_"
        "auIcwZp~N6M`)DR#QD4FS{N`ymm5Ec`eJ?Yv%7&e4!@p+V<8bzA815FXtOTn(@O;234+Nb)`~GoWgAH_z|sBzyv{I%DcfU|D"
        "~fE$bZS25g`IO@+KzaSa3f(?!qEm%8CkTXQ(Q{C=~2RkW==~8au*CyHPQ@kzL+8AjAsG3Bx-gClJ)oY+jqrycRVIX;2d}E+("
        "R6CP!b=t>N-{$mLvf1=JEa1#(@eg23v1#tU$MNC=~O8=)Cd9UF_byjZtnJ!`Knm_pv`lJPY7(L*nov_E4Q$h{7%m?+n`f3hs"
        "OaCmBQW`&jt&{mMbLQ%x%2_G|$o2~~)wB<xR9IWZSU=6&&2$_!p9RrZ;2M?`0tOUH#NlhTvaN>7-q&|~@n3HCYDfM(=y)$Pm"
        "Q`I)|H`H&=+1>!J-Rj{$Xx+c<Xuiur;m~e7hDAEWvl<;@%Tv;*6_mGRP;}E6Ir5R;Wup}8T#1xZjIPC`bJ^n0@TOu<|+B2kb"
        "b#XB#ahsw5x)M?DOy_b%6=U34e;`%Tnp;6dr)jK)%NLgj%ar@;m|pq7xD8#+!I-j`q!*fxY3D><H(Qij8gdJuma|b`si7Yl7"
        ">qa?Oig2@5L7w#tHTb4uuBa%^)-03ec_c)#Aq@{QB$$j+(eE1Q9HyaitwlZ`aAe_=ML__`6bwtp2yabux}z%4Fr(}FVax7bR"
        "@jNB2o@w6lnfB9%6WThR=WWS7MXVv{V$mQ><A5ZrCB3j*aQnDg1s{s0Mt$hTZ@}e*oB;WXfqXzE2T`6as~F@eyR2gTFM4)Wn"
        "K~Rw_hT+03vRU^$bH&?rsk_=5r6j7*^rhUkz;?DIJx^A}2tbkW4q@hrnw001BWNkl<Zh-+N6SchWKfHo&&c#aYoupLgx(K^S"
        "U{M+y0m%jF8MCLP``1>+OaWw_oHAhf)5qJ!IF?l9;)y``uI(baSbBw$ggARSk*elQyAVP}@xH3nj5xQOa;qiKBR8+cFNC844"
        ">Db1vz55L;hGTf63v6uML1T4W%vSYC!w)|C6Hzhqyd@`+g`nIU9FwaexL`3RV?h=^lCPW=5?N99s$f~(QP=Gtt`}BW(NbV^8"
        "w+0}ZK$$>D)algj*eX~lwKiROJt7YO43p&I7rVoU93sth{;P^qIA*n`^)GK`Fa)*&cB@%eVKhmRw%wMF366bo2VRvL<#*Y<U"
        "Cu)u3On;&vo6y>}U2Esism2St--Wi={GI)E<BB!Jp-Mk(WB$;~38shXW$pY*=~rqwx@oj2BeXqUdXm<BOKqrmU@*c<ame@xi"
        "y=!!+`6)O&%#iiNk=-oVY9chKn#WQ6$kyYFB<oD1^J2hV|F@`3{L{+KUtIqZvXR(-W9mOi6i597%U?N$%XdIS3}_oSeqTJft"
        "Nd==-%hxq!h{4%OF2bZlqn3e)7r%4ex9FGu&6tImXA6L>C*Z@tZD3)AoZLVT>djnfr>nJ)Fe6J&^A}41Ta7ra;mWI>TCGt)Q"
        "kxq`?6urR5v_FQe8fcd4$Z1BJ{lUZ+lH<EQ@kb*?vawP`Ghal<8;LiZS&HNy>vUU~%tCC`s_1w<9JVfm0<pE;M3Z_UsCfRIb"
        "gV8ofw!yVNzx{2jwoi9>=>pNNn@0w0K!-z_rs~ENQpu!MgcpeRfO{euG%d$8|&#_wumteJQ>fEc9his#c~7wP{j-lN&dKV?>"
        "_W@@=yMIeDvf1S78xmbsH<2H(?{j{*V6zgXf<jIypkEsUr@Zv<om?R9ElfYrj##+rRpo__KfazvHxhh<5)1ceZL$X$Er@FVD"
        "Jo-09-xm%feSb{@BGe+8YxM>zQS&rzy1u(Mvr$<Yf~xf$XHjW}(nb6-fy3MJV@DoA3qBRGXJM$E7p45g^b*`_E##3xHJ(V#z"
        "&M(MYT99_nHS8%Fpn1&?M^5#za7LLB8P!I(^mz)Ha!g!Dg%*7OWb$~^5iK(}b#5;$Xj6}w+&qECR6Pz6%A@CQHzttay(5x7d"
        "s){S};c**pK3tJpz;1`UB=Q6Z`x0JF19w>fW*h~9(Ze~`RvJQ#4W<*BE$1u~>+9=SU8%t>*-|)k2W=rIE{IyOa8>76U1fG55"
        "vDdu1;EM8Q7RU3<7N$UR29!D23?zUVbxPbRHuJ|i9do{t|Ll3oL;=dxM(0W>&P29<cvA0b_9!YJ4t|W+=kU3qY(BH_Ah{-1J"
        "_Al(xH1ehPg;Lxm5n1A`(0=j`>*RurN${Ea^CbA1qY)FMo!p8Gnx*e%7UOG$cwbzH2OKxDd0WPZ-t3ys(+@3P=ogN-nOt!@s"
        "uJ$<oRKoUgpj%~=sLY_CUoF|VNn!DO6<_AVE3qH(;u#dV*)V45Pw$%2q0A;$4Ariqu(Xh>_32(?;62+urTax#ddu>+;02V)m"
        "$Wg^#~cs0?~cP4_C!ZOgBFng!dm+?2fck&9e9~X$d2$34YcJsKmbr+8xKNX_u&d!!_ibyc0O7q@ZZ=vhYa5@;_a(^HB!cSm2"
        "HNdVx_c=l|5YX}=Eel~W3$&<+znDK?pw;tWl}%9)8MOL{Bk3F&dhXOVv3p;~qrEmXw}xOrdl|kyHVj)q9ME=Vfy7otv|-ySE"
        "M+R=h^m#qU2s7^KyK8*;_@XX?K9}BRorwGp(xm13!x7r^*YSO0tL&4M=zi_gdc_&gfkIsn5K?^(Ia|*sY1*)fzA<S9AOeLKT"
        "t)EovCTVrBlBkEUIuwIl5$#FU5ig1UMcfXG~w_q8f<R7_pLI;Egbi0#xh<n$0!XMOVVQpS*Z33QIl*m0q1m7ys|S`qwyoagJ"
        "aA{jcCuJry*!m{;KxQp0I_7x8aTCbZRwQ7sp-vA!xsl2&_)m(LEsAtud}uTDo2qI~!MZLv-{J0D1~kv4GVk`6#%b%DHQqmk3"
        "`;gd&#CcO8hZ{v?Y`94B5MoD)imvI01;8l^p`Ip=SYyi0aarQ)xV-$n>0v2PLoy2t~cqvvWv{^<HWoS@VkYv^id}QOj%*Zrb"
        "-!c^IRfD!HcCI5)S@HIB<I-22WNAT`*+0Dg$i|-O`<>pa8FI&C%6!SLbHK79F)O07F>8jdWyhEubB3^GMQT>$WoZEXzl40h%"
        "IQo)i6jk1use!iC}4Q)=$Az(*Yc8^M{7zG(G;O)gDUE6#28IRGSV50M=*JR6}dM?sFqB;_mwZ<%U^p7fjWd<;=O0X)NC9coI"
        "s%n!gBH8&A0IQ$#Z#LP87J7<+=8-P}gWoYom}a!7y^dIqvj^==DdUD&F3%qgcGa#Pg+)VnbPSnD@BO&?VFwWq6YoDk~+7#yu"
        "i7xa?k`T3yHS=^?uPiC8!>U50BZ*Zq5UZ{q&l8zO=;%m}TkOPO|6$~ioK@(4HYJ-~T;Pi!m_-NcRi+c-HoNAId5Tw0EQBT{^"
        "*H<hV7GjVlHCu5AJL*$D#3VIDu--AOF<{0RmUrAw1T1D#Lr{IhIeO!$Pc<=pRM(1K6Qzxz;UbB|^p>ZOYkebxS-oYUTqn=Eu"
        "7>8G>7O)sZP${|z4U7^`)*@yc8&*!x#f1{cq>PVxy^7!X*0165lYPAS;u(r%M>4$00pGm!5Vb~C5*zA`72Lgl2l{lnz`=1Fi"
        "{=VyYxkg6Hii5=U*zG9Li7#;ys^$eP#w8i8F~6L87}Nf4vJbvccQ=?N6-g^&!;FAC^t8tyQ?T075GXM<;n(f#fgwTd&hfNj1"
        "EPf?)x3+C?IFdkT=NTiJ*}XO2Rj}X2C+N4ami!NgKIRyot!`n9~KA;i2OJtXu(#!mv>r!?OeY;6MCZ-1_ndFzOpJUW!#3z@|"
        "z|@kEjihDaPegLLr}GZ!9miic?4!E}5IBkH2$8t`WxCVf`hBaxS@T0sbqoj!}57!!YjPQQnE0PG!{iK{%VBiLEfM3<^C=@OU"
        "YGpUZbI7P9<T-e1TMnND-LS8tH^`_X0@WQ31Oc?mE9TVO5r8o&w`C6|Ru(5g<vyepsm4Uk=Yc7`@6pEX&A<;4Z;_5;ypSXCB"
        "{XjTCXb;5G>Wlpl^UGtbzN5jZg{T#pfI36Fb0VmXAQhKq*pBX^TFOZjgyId5H!HvxnDteZXxE^mnTOfp%#kcTkunmkVK5(+#"
        ";7SVH<OtY&EP{ex@(?0qPh}J5;s{xgazz2h3v}Wi5-g+HYqWf1$tU~Wp)e8QS`D;tyjx37VtghGy19Ni9&*<C$A9^7Rjp<$#"
        ";6(;+CcB=~#5hed9UB5l3=~jId<vY+4xfhmv*J>r>#c5MENEQV^p^LV=8DRdVVS(#FI-gd7WRI2M&sp<Kf5<`#->NsNGd?E%"
        "!ehLHJ&lM(tDW2LqRx9H$t|4<gA^{sUbMlrs4@>96ARcw^Xpy7J|;5oi?bdK@D#*Mpg;kSPEn;7c}rj~)1-T?ja0G&yUgh9e"
        "q9xIhK^!!jzKKlR6#~wOEnjlZ%l*-tyHSu?TZv&Oa4GhK+hCWcOq+1R%PI;Ztz%j1_IW>mr4-xh*pyUz+;||V#@|QS$_Bq1N"
        "B}!_7%EH2paupRjkCLef+AE})jWvv^P@WEC#IM^qXvI7N@<jO_s4-@SiLv-;&0!OfQ8==v+c^1Ai&R*$^mt;i%u$AjL_(Uyn"
        "o^VqM~8M9<dB%O%F$$GIhu{d8pd!eS#*iG@pq>YtvnLU;y}FBrsEl+fMYTZ-}$3Ig4(q4#5<7S0Yr2cTA*0T!6_FcDP*B>T&"
        "d#du!Fr9=VD7kLBS$nQ^I$0A&3OIduNv|A>Z>+tJRQqEVQnO=BAA&6`JG3$4AFU(97GXYATKf?D8YA0vYQw6j$%yUAKuJe)2"
        "ux{YU}{{R3r971q2Iq(lse7-oE|l=PmG<Efb8{g7EgWXM#ePSlrS;@Jq32y^zm>xEG^l6*Z1Nt)qh5hcZ&tjXy}RS>T92c(("
        "dgN<9-%n{{Vj$qRYDfKj4B4^j>4p{+}6=>JTmDwZXm2qw12f2k(7&7#n7(N5i$%D1bpF<C&IHjtH)f7KoJ(gqQ4B3++I8|!?"
        "qDPuup@@QgHlT@VO6MTwljqFLQf~BAj(0BSxV2TmH^22wtgO^v=5$fmxB6FDxB>j3mu5>(6L<{lzUraq#7N>HKK|(w)T(7{u"
        "C1o;Sv(VzM-Wg&!}iXmjLL}W9i5zuivPjR4jw#sC{4>pAN~mSdKoU&<wXaI7URLgo9GTN(dwMw#=Uh3yyyKx)LQeI`#M6qGk"
        "_<4jH`&}wAO0F^9JbkTbRu>G#V@f>4ECw{PY5Ez5Oo!^2Z;dv9W{wqYF{3W3eX%qt_o}I0=wfbc}N|;iZ)<3r?|si^EgQ=Yf"
        "pQD>MVQ@;KW&#QJItE`2VwNKm(}ooy(23o}hczFNR`vxI7`jKSpqIYmXK=)$~p16%ZE3nT0wo}xdX5TYX^+10fMs`VPy)>fg"
        "Lj4>PtqDhYXJPJh#%=M6CUYf*KOJ!NlPma&gXs+RHBPZzzj$6a!RR<kfUtJu*s10E!EhNf0UhGYvfB4BB9zD6ht;Pp%nk09Z"
        "f!IW~whd?d4vMW)Y_2wN(G4+M1n{C6+T$t4Y96!5fK^z-?VSqD?n}hFgO{g$)b$w7_6^)DJwO*tnC=R?XV0;*zKgZr{w@5)z"
        "y3o!-}@Ym6$iQ80)@PWyrp6>RiRUsEea;aY%Js=W4AG4zGJ%&yWqld@=(STxp+&ii>hluo$HdsJ{=Em@YzS$xy_N>eRO6Cmn"
        "G0Wi{lxp@G?c7zDOg0FdZU^dw@Ph;<pfuuVASY6wE4CYwI|@Xu}`*2qvLq2lo4n_nD&6RMDeVh@zo#V@2lev*8%qckbc%=tQ"
        "L5BxlNvzDW5R>FSd@)Kd{d-VuGo#Q&&S#m!s0*jQ_d-9op0A@lJ<u?oXfuu*ED+wI_RZx6OfE*6RDJy<ysbSE%$220bwXpG("
        "<#N($Q<Nh1>VA(o~)e6kKj*&mX>3Ijk;RWI_!sU<u4YqE*jmqLa+=T+iKZiLTAqhMf^A3~?IwfylF&iVK?Zdo;XqsR?UBI!*"
        "5(z<%RB?ayeF;YA=YljDR4%5bjwHQj$XV+3lllbl=dvzSK95M4XBL^hR7lN4?oJLDqbz)krEnrqndI>-7K;y-*)pmTOf<C>p"
        "v?-+EQwG>VJP9R>=5}ks8$j#pOKo)h73^_aYDKvr#?muk0p^GlKI90jpGIW6(XV0Vj=t@sw&CTpl6%Jq)?;~CCi)EPK#2V<4"
        "W?FrlOpsO^P@5vAMa4jkRqc)-mZbD}dRQkvuP7zlzEY$$%!~ZU)5b@EFAtO_Afso+h2a3=?mFWZuUtRN<LA`rCCxol`h!j7G"
        "UAoBWIjuWch@(L#QR!h{ZA1PVD#gHvuoSD1C!Lw7ud<<t=_Ov$I@0?j>eJfcx+h}De-+I?OpG;NF!c1|!kdx5c$e*WS|--R8"
        "|uxgQ`nLwu>9tv=cJfhhI!-<#XUFtdt1*#cy$g@x@IM7`e1LoHf$uu2Anu3IRp%Wsdi9|O=(-76ND_iP(8j4Dg>SY>^W*o6>"
        "jK)zW??V>xa!nGEh-sqg!<$WDJ2vjTaUVN(ZlOKs3NqFo3?)FENG|P8b~kn<j9bi|&(87bkM?nv_y`KrCfc<8!}?|pby5^a*"
        "yq`4HoC(J&QIFV*m;w~s8}LmkYa>u(jr2)?}>Vt8+tCUp;~v)?OtI)4}zuNdqA(F-WjxneoZm_?o93@@okHz_}=3m;#+Ti1M"
        "k1}RXln8nFvp)Z06sgpozqOnnp`OrWsHv!XPRm{LeH;Qrz@~+ZoCInvLVH7i8B9oY83X>OSW+{%RDsMESDfDEs#nM~vvV6j)"
        "39h}Rxjft3~19N)`xr@k1kkhl!t%bu6Tc2+F%JXkPZN4)qP*LibX2Qn1xIue)_msxmucFxy1W!X8(*CakFbLU@rc5oH?xuWf"
        "74_>GI==3}^*LH-Q&k;IXTbdE`IeE>oajZ2heDEt@!@UQ0@$}gv481-cy!jAYH*Vn5y`Ku&T5>CBx6VPo^0U)D5oIw~_xRup"
        "H*d{RD_3Nl6%iKsh*~<%r-1D9Cr@y2a3oU{a%!3Vcye-tk;mAu1fA9u^0`$!eCwA`aBP%{4xT@Kgw5SGxpr4J*U@ebkSkdD="
        ";Ke}jUzGJe)rw?u(!7deYw{2`j}41y&A#yyApM`xw<3cN%3m*W;p%H6Wn|AUHtH)&v5hBEqwmzV?+TdCXD-vpmzosCJ}~K9("
        "v5_)EFua(sQm9WNVEk`u#Q*)ruq!gbUITY~)-QovDYGH$bUT6$G3~95>cCg_CL1B5M|6Jg3NEh>^#v-U#;}+(LgmhGr%R<~~"
        "$ofm*!;JEzOF8Thf>CplXcH-^j8L)^Z#g`LeUTwY$GUaO#5En{_M1D}5S2zz^HBKWGWGzH8F)Cm?CVd`BVoLoWcsqR1hPydU"
        "53~S>ZSdH75D>)Pl6YF%^Zk^)d^Pi%?v4rE`&ilWN{O&!djZMUEMN~aoYc=R`g!btP)|=}X`w3p04lyy;P+WV6!8`}YDZyb3"
        "Oy>|+ho9o=>~rYa1YiF08xpBA?6hFg4<}#1xHCfQtOZ@MP_8sksx(9rT&MTR_6|-ju5fbIlAvgR;zNxhjQV})I5xMoL@B~e^"
        "2XhJ$QNsXkwZuadAk0pToB0>QK0B1%6T2R=_S<3B?@{VMD@r!g{z0q;s7t7J;B9AOFWtig%zBi55)t82Cf^MJ8}atw3!Rvpw"
        "CcXQ{1&_eA}R5qfawCy7VrKF+Mn|oKrESNFcL(FOE>HR`Br6H*ojfO%w_Y0)`Y^-Ci392QSg<wFPa;pl2GG5)fc_Ko{=8V2s"
        "0~6Y(`meSHEHiUnBgz`_t`7nj&SI20s@Ydjr?nO{h2kWu>#RfH%fQ>eX5%r6ck?70wmm|PrTaJrAJs*8<k5xrBAKn>izaa(f"
        "2=<><1V4B-@J3T2_YPCA*b#f7P%z_ZzZcq3R22oIM4k}F_)39!i;AD*z^<=7?mBMwY660$_7i<}O3duevT?sjemsf3UZr?~l"
        "tz#B^z7$@jL_Lu=w7`v>O*CpH;qY(-#@xwL!I8p@urWtV4B2Jz<v4lak`dKn0muj^j<_!_E@b{sE*T3Y_P#u~Zm)+{rz`L|e"
        "R(#ww`F8W+W@{NzI0HQoC9-VO_gEd4({B(i95G%OObGNaxDH@lysA*uA4bQe*7uJ)MN3YV_0yfOHVBFljgW!bXQKp&h{?Ok5"
        "3TOX*+MAUUtO1H}c2uIxXyf{!?tx?Vfx<zl)*gVHhbGYB{{~>%WU6R}%gsiSR5Ei0pDi%te-{6pt&SKFKJG*H$#A-<u`~coG"
        "ev%qM8(O)0(_T7d9s58wS4{|qlb{B!7D7g7HLMNV#}9_Hi_20rqJCU!R~jXLa{Eh;(PHgI%thMzongwon7wr<~qUU1PG^hH4"
        "6F^swA$@paA5lx;-kas?p7mg0c(Q?UXBv=Ff)KAf{CDA%XVp6UUm6!Y;i}U#+#=@YNUx0j}fcM`2lDOGZv3PcVo?0!;6Kt*R"
        ";2-{X{{Zj*t!=#XtJ`?<8yooGckbfr-@b|8{`Q;r{G-0mD>O5f^pMHe7f(ITFHcS`B#lDM=Ojm$l~I~;MKvMET3qb6cbY;Nu"
        "9RI-zOq@!I~0^uQL9yipg;5HQqT)Ck;NyU5*n<C>d8b>G`uiCL3gp?HZf*_J|k~&$zv4Tiv<i-g+(3??<Xp<=kr(M8uFS_9#"
        ")EA^P0atqU61L-9kbp_Dkh7ix*KVFJJ3y6v(ehj^)zO^c62oi2ci4;U(%NV-NXQqF~E)fGRhBO`1I0k`G!Yjj6U4*ZQ9c6SC"
        "vY(7miV6eN84e3>l<*GT@ZxV0}`{dpb~^JGr{S+SRK<+A6I*T=Ht_e$jwerdA^jQg_Jj6+%)DN<-$^+%$p&V0zc$wc^{Vh5p"
        "H_`84q5Af+vK1;*xxgI5{K!ai+wupc4_kRx$-na{I;$d@hUHl%u`xk$K=U==;vATk4Z3~Y-+rx)HdW0yXMM^;?I&|o#NQ>)n"
        "!O5Z5Z%f=7MSN`jA3c5y-E_oC$zcQJd6-9$a3`nJi6r>k*xeGrNv+0sE(T-|P$=4X<KbQ5xIKUQLWu9BQeBLxN8{A6n+Y8k7"
        "grKrM8C7GjWxXW)_qte3*r!^l8YO=HxL91bUG7ErU_bIW>E&9R)_`N-pfPylK^*a-V-WRuho&lj0phb7*EEYj4`=xzwyQ!Vm"
        "Ql)JX2@fVkEC2?I|WfAPt=t`Y6|HLQfz?q~aFQ$d!;+O+jS6(LkCzo>Rd5Wy=sA_U6{6y!LOu^EOUTPedf<b1Ks7qjlNAgFA"
        "P`ug)6|g>n>yGZ}-j7<2Ou4i66n>12V{?e(E)6jv0`>9i$6E19verfEB%SJ&QzS=vQy^#QEvj&O9eSr6f4j!Mpz5sz3i&~@9"
        "?5YZ`{(nb1}nR!&p8wjrs0JVgR?hJ$87?D|pMZyVm)C(o(QH1{08Cox&V=*{Gv5<pp*2M#in~7sPOQa-S1bA`KYl&V{d5+7b"
        "G}bdvD3wvF)iFCd!h~k0^dB+}S=bEbUd1!y#Xl@W>*Z7Q$1~jc(l?-Lj=V|Y*H3h2v5=tDcJ~4$Yl6H!hZc_Ek1t>#LakcDs"
        "dt5^Py1NgWDJiFyI4lCyn<-K1!s<0qbc15$A)XGZ{oY({T>WG5o-kou=|XnnoZFsXT>mHp+Ou~Mp0@M$*~=a404XR05GzF{~"
        "9)Lss(Zd126YpVDIoiU|(*`Tk9KQR5=<k;%X#?Tf5!CB~iRd2q#xSz1BpfO1^*te=?WA+4IXTE-!l+j!8_+!PLl$G0{0WLXn"
        "P~{hDM!2Ip7MeIM00K-siVs?(g;!HUZ++lQx2<haLyftY^jqR2|ohqOaZa}2Wuj?pNo^gSI7W*u$zFBiRxtCDrDvXN#ZgC$v"
        "*&=-+0&NO(zQ~W@brq}BtT8=C&W@X0g0u$M&O^!=7js{XMB%*1O(6CsJBhokuSy1^}E*6d;WLd|Y9#<?}v0%ytJC;CShJ&*U"
        "BX@djZ9}*}JU^mjjP2s@uxk=&G*x$03+DMcy0X~EVM;J46^dA0-@rUkQ$IAtL@{4RrBQ=vIkHLaA0CL`8C|Psi$cMNE~0@*)"
        "IYTf5z7$c_Bry!0xGrxwQQh0oWUQD&^dSpt6rk94yN8fvJ@AEEg|&IroI$Bsn{hIVWe(-9G#emsUTyxdq|=@$9y`WX3YEnwA"
        "e?^1maE`o7NmJfBXZSJ^2`Kth(?QU0lBW3~QwVl7P`frf@9$@kGeR<e%kidiik;F;QD@ptjmXb#+zDXrArwLn}Cl6b5}$#YA"
        "r`j;<Nkqss__BUZkaqzLeRp{oN64~i*BhR<wJUXijh$9S1EEjRt;=#|{7m9<szC42GWCHkYjxNB3r`Sydi@zwXg1TF93B={*"
        "JlH@sVlIxn+uAU}bB(w?u;&}o;VnH5BlQ`<nWpqVkGom0#Q&F&J@<mGwj@&dro1<1@oER%C3P$MprO9S5`Jap)^TeGGs!lh2"
        "$|-eNDwUH9LAoUPez6cE&VF!(-+cH18p9?oyc0=YNocM+o6EJw_gm;26d)}9xn8LruZ<HkG)ca94c)oU6JukU5$UrSA>qG?Z"
        "A?n`=fBt0j%i;iwD+|5`u}+dYR9!eOW%7D&5)P1e2(n%tkAlSo@E@cj5Btf&z3pzUnlKnk8E6<iHx%6<l{OjCLA<rFqyMTcy"
        "n1uE`8TXzxbQZj%x(%Xc*I{Ml-zg{#WqbKmE>ffWpB#_d*&rr;~<{KKul_%@MnX{iB!I+1ZiY-<OZiF!|&N-e>|#sbbg-(Qm"
        "h9Bu$GXRk1PXj<EXvd$4mH+mA3DdN@5hl1AZ&Kl%_uFOYkPqBKpnaC&-*uEekTXw<8C_~0(yfB%;-n|b)j$3K$sW3qTd3X{{"
        "bHrn)iS$qM{o5P=SjU@=73NSzmAh$pdPDT7gZ2~<JF!Frp8lCGET(w4`mhW^&n2ZA$c7S9qPI|CNRTz&^wDY)m=PsthA;#S<"
        "MuCTdZQ{nmH?UT#i7m>X{nhsnO?}CBUR`Zs$aOi^VYn12nP`?>^u{CPi7H14Dz1ab^D&>y1j$@5B2QD0GgJiZYz+k~%{6HlZ"
        "{58m>v=A3<MfmX11l&OirCp$h^SyXB9d>2Z(l@1=2*d6eHGna3*{22M-!QZu@RjF5EJQQu0-1f?5u3!fBxV80C9c*{r~)5zk"
        "#X#5#snU{P^qmzuONHcCPU8zxY>}Km9W_d2tag&RK|QgJBs6=?BJ(F;V16M;vp)#<Q0P5*P6s-})_R&9{Xd-R@q(DZ98=FW^"
        "D`E{u>ysSUJyd+4@~P;-iCl<FwD6{ypNc%;}`0qR^u7%;*?M?`XNFvWD4Wmqnkr64n?#+ilb=!wTUpCG@O!wx5Cy?lhx;fcV"
        "X^edSf3wVKtP@(g04vnHI3cB)?zT)HsFyvH~uDj%F7?)~jHf{XY-~P{JWHV1(jHVV2kIyj;#u$65T!3q<4eab};Ip5aD7a<p"
        "?A(&7*LBM9D<v6ok@U{xbUN{6VdA1va0z>wWOFbM001BWNkl<Z7*HV+OmNxmz}ef!bm~bE`N~QeoA#=Vz$D5-H*nSJA&%&PZ"
        "lHD95(j>cL|UCbCL{8yYy`fJ*5wsuvqQOnwzk*d&wL3{oldz(GK!;sXs(LqmmVt6;yI$WCpnfFcyKftAtbQoQ>>S&sMYf*<m"
        "Mu`&O7wzVkTt*lct5-1m~%#CDAdCSY_c#dG$hw=V**wa$2aR@^zKwu}iL2wqR!+ZPtNG65di)o-Tx`T9w_5MI<Y+;EhLM;(5"
        "wB;dq9do{oZRqg-^vuTG=Nmci%CMUFp5k1@Uv*?5bVBP@ow@MoJ;I!aZAtltXT!U<qA5y!Ofm`P{p7HEyYG9pC|B61%Y;}Ol"
        "J;1B_dvOvMjqh76~yq0h#3ptBXJ6}Zm@)B3=9s>G>ZRO$ST^M%S1%Cegu_QHcL7VfqO+!M-iDF%Ky12D*TkZh{04t#aH)q1i"
        "8^S{yg$cr83w9%qqD2%ejjv*N$jzSPtfjVWnLoNL%4Dps$@rJo?sQ7tmV%rP%)J0=Foc^=P{I^ya0PfhTs`_8Ca3#&=izNkL"
        "mT@SGn8{xbVozD)e3xYG#aGEvu=y9K+WgimWvpLA<ny97`Z&|yzwUbvjFYMSgsR}&L-ojaPDTK3G^AaIhq^O$vzSb3%*a1_8"
        ">)1g1L;cS#+fC{-V|p*LQB7DVd%8F^XM?(lCU+RH?~`m}6*qmo;il7^;Tf{@q_kezS+J@&xL_#Go@pYdFRES%}VgfXOI9chb"
        "W`v!&Q)ATmdxCnx8EoU)J+(nLhHl>*mI@b~}TyKpU{rbI2Km`qt@i}o0an#bAs5Uti2szKGJ$idU|TLf6A<GGr{-WPjt3l(f"
        "`R%HZFej^Fp3@v6n#mDC_adUGMZ#orx`u*=CrUI3XfEcwh){1DMj(LzGL$4H&%Mn{vbY-JD7MEEQm3=QA@uhnKe=aM?_;atL"
        "Qf$!pkrg%a?<;GFw8rEkQ^IEjAQ3x$jY>m#UOM(O?IKF!gHqmAijHL;+3{tM>m>ec6qyx@L_{+~ZsD*k63pf)f9v}Clqoqm{"
        "*}q(a%?K=k)~m#*<30%m-&@EJ1WeV=lpYzrI3h4G^Z&4{QvqxIL#Zc{Ya{U<s^W#30kn!SE>kRQ<&N*yq<^WFOLyKHd@`0@R"
        "ey_!N!v73Z3AiS%ClKcmFPa^yBYI!A8N^G>A|v*U;&8QLV4x`1~aXLpIs8+aQ%Bjp?JIa<yE;_Qn=!^vUvQdhO%p?Yk&AmNY"
        "M?&tAgwVrjCN%{U9m@n!oFq=FJvMW;UydkU%)C;kAnN?r=PDCBgejJF?tfTQCVIJ>-%I^)i*yV%*iiKDY~ym;{fZ@={xPLEC"
        "z&L*hPq6jgjbXzcVSa}Egt#fHe7|71GM&glj^f1(f_ApmtXifp45~5ZrV-ifIkfNwdn?(qEO!V*&GsJ>>Uda`dYerv1*Fkfw"
        "DN&7$`l?KG_+Bv8gRc6L*Q_e&v|3^~O$3@2AKU9|D7t0gMGpHt)Ead$uO<JvR<B~w3(&s0!q)0G{-^)(A0S^T!pptHe&-PSR"
        "rCe+uMXj8HY$38U5y2nj{e0dtjPq0S`LLu6<U22?#decauv|Xfnet20*CuAaQf`26amAFbA)kIy5ZTV2Ujm*Emwp(JcBa3z<"
        "jiac8A80SD2|2%z^~@ashdUb&5Qj?zlv6*sRkZEGPMaY|Mu<4@YMgLd?E@_cn$DPxuR0Cug$3kk}gfV;J!QB_oo^rfD?5zx>"
        "1h1NYwlCT_j^%V@YIQKuz?wit8z!6kC~1rVOYQfLA|Q&3M*3+SivwO{#`NYM{YTjJkDVxeiNc;n$s+_|$OC>A$3`mTNO%WsN"
        ";u2ife^gWRgGy0-l<yc6Si+oB%FkwMr%T41tu8_s~da=72PXif&X&zCh5SGKyrHSV12DUdhad>=;et!gLU0j`a#A1VEn!%81"
        "0t;A{3Y)cGLjR=_3Plr#M_ok8OhU2g^^$j(>*dO^C9?<>`mc-z@Vb2&p%zpXc_GXCNP-ZC8X?C#P{vCsEJDb?;dUKDp-cKWk"
        "qw(ryKoeiV}Wb|BXX3DGWfNWw?sP$M{ZaKM_=cpysqTR<m%FObF8UTRhQaBSk40DtAT959JSGSn3e}zFsfxDg(bOmc)X%z7G"
        "EfKvGg5VAeXZc`KfF^8&gDaO0bnphGQ{?u1j{GE<7%xV^XA*YqF73O3l#{H%^X#N%kCiR7a^OmrHV<RMWadJ~_gTn5ICIH9M"
        "&Y`J4mYpqn_~znnO6voOpyNOIn15v>r&{ZNI-%8ru)4<fDf<;tlVip7HDldAC)>VnyX2FhjyD!V#Eg>R-goh24IRJt;Fohb@"
        "D&t<M++S#WFVv3k0!k_bFcEB7PbBFLyu{9KJVBWjH#p4gL_tE#!J=ue+#rWcrAHZ0ID4IGhPft)T*CqZ;!B`gce4z-_&`@O@"
        "lVc)8h^H_2@!7K{QlNdcxdJ_!qjPWo-{Uz>(QEfGph0C2A+MM+a^p4aFMYHGZJ0CGC$+sGU0zUD+M}@W<Ooem3FIuwSZJ{zX"
        "VxaidWQ$cXvw&pd5^xJa?IZQkN@+(gXUcqPx~K2r8i>eVC*TF1bIyS1btEkW*l>*#Ccv_y2eo|d03LufCWdq7S}a8=r2%oO%"
        "!tmY;z8%a}1_Ltr)XLfy7L{?$|Mk1x-lOMBs>68Z7Sf3i6f)Q;D&%Mymk>8cF@UA8F%Z>+%}0AZ#)HA&T)kZ+{)GY2&Z{{U1"
        "p(1#K^+NF|A0V-dx|mPqbW6!XfuB1L}0N`xc9%sh5!%$#w`_&2VjQyH3c-6BE?Eh*lXW8=Sp=>CfySrM2OeOVEfp>o&xVcA0"
        "pE1LcOf=6}?a?HYOC*qkldf7U3{df6yvk6Bwdd<#_*A$DcJ9qEmzy7cO0LOp)&k)CoY~ZwcV|3i#bgqn*qVR_tV}9<qEWX(?"
        "riEo{8^krr!B0N=1n<1}F3wLMq0?)NSY!WaU#`JIaRV!bRfH67b;r`=Z>_Asa!hnOmvEh&SSy{JoMC}g8O23O5BmpK;`K$eC"
        "TF`ajfK!&CgYZ@a|{wEIH7=waSgq$hXq1ZE6iDjjNbf!AOl-EQ@EAn`V#q~IV$;*RCRJ%!>q=L9A{IPDHD=1`n{H9CI8W%{v"
        "~>SA8x*gQne&&B+Y8K*K62Z{i=-ohMjZds}A0I^F0w?@LbMM&(ZC)(Hr)$*E*AHd}DV9H`Y1QjnJlOYppJVoB^$KXlk9Gpy("
        "7(A`K*nG4G9`(nBPq$i;xdCZ7pGt|Jj~g%#T0SaQ#hhO)l4hR;8HEY|^1L?-gIj$4SQAy!w{adviwaOUII_DwV^4V)Yti^yw"
        "HD+)K1l!RHR%k`6Y9sHyJ;lG4+{{oZfDb89UUObyXKW$&gCr)XBMf@Qwj#%Qa!H9g^-`zr8pP<@Yg}J_q>h^6Y&ITgO0RmQ~"
        "F<yT9A-wZ1;93c+^#%r$0e<|$@1nGF7r*gq4O9#jqsx6PItK_^&++o<_i@xdM1G@&om*Ql6&uNHA$%Ky3lHJ#nU6&<m*|LaK"
        "E`}DmJW}b&04)Iqs!;x5&8@uRfs~kFmp6;^yMb2*eW7_%C-u_)&auP27*c+YPpPpuEBL|8Mh!mhSxubVNReabPyhk;boYF$k"
        "`<{svEfKC+G~%aC*@fq=GPTxnjUH$1v0wMYn)n`v`B{-zLC{V3y#mH*Vng<O+tS;_9*|=>&|_pxr?jTY~g()272OXYAr5<v2"
        "oaq)h`6xRbLhA>dmwjxbOvub?!VVbEs?cY-K3P|DYF*&ZQ?4QO^5hDE}<0^grNB~y`{rD8?+0O7=wxR@lFAdU?z68dK`RwWk"
        "in6_@f;OLSbO}d7HqDpWvxn6uuK}1zUf`Hi-&!&uPAy<w5T<L<#B9r-Kd=oN`Mz#=hgU{ktWbvchs|F#x|Dr`J8)I@&ySCD%"
        "%080VHB-7~peINm8+*6lpjvWKF3?LV2PbbpiBpxDq%&})mA2->@1QjZ7eFrhEQEyE&!AgcCD01OPRahm;ZS7JwW=jH75rYcQ"
        "WE5n-!~0QIxpX!%5lr+mYI#@syR;Tl+N+hXdonN2IR5>WiiDKQCUze%3?1-r$a=QNN6OR#_sMWTHOu?gDDi9(L0R(p;}6ZX&"
        "2EM`KS~fxa4(74aG>Xg>Zy4!^DDSzmwF-orn?53MU+?1#{t7vY}w%#qod2X-bPS*$}v4#fju=8Z=g(hsbLY>UkA`*TTW0A0a"
        ";7!?bmXn~frxB^Re(JQdHs&5d=j2VpR;nRlQ}1E`{G)L~d0&nfVNv5;(A92e&-SmhF?a}wMK2&fjDv(Xq~I-DT(L-B31$RT3"
        "G5V4S;p(1lgnZHM}e<%nC)ynkW;&rI&X~DqlnS_3x8$G>b&x;{rns#>pg8|ASlp&`ok^DX9&IHdcAE7gdv0yH1Jj9EG4rU31"
        "uoJAVP_ACZ(aRIza?*lfwOJO@FRyj}%sdWo_ih7kKdfL86Uj8tzv`r;NlnKW$367=I+R#Nt+c?c8+kMvB~<G<Jli|Rc*>%Tv"
        "0X08l^hn)9EBY4yMOR)9Gvv<=+QY;Fcm<-jhovT4n|@(U?~RtaEyQX(Vyboori+*cF!-;qI6kQ(Mp4nEw75P*B-BrETuUTR4"
        "Xm4_<tgm**$)pl8_Zpzo-b~*V6lNA;?%pf#>6Oq)fyx97A*D9i+`%CITW#mW>QwZ{#x6FXItr-_IUWWF{#+LB`xfu9<6j&Ez"
        "&kXn9Ssh!x2Yv}+bV+^g6a{>s<Cg8lFR5$90o&JD@zJv?vY_D)lX`||s*J@|FrZshTCA4p%4pPBSZ5lad|q~hS^u^0tkT%4j"
        "moMCgTfW<UH$#zk5%Cc`9A0JAt@y*-YD3^InGrfgY6*k`crFZ1sU_wW?=i~gU2g|BT@z`!(BA-u<w>jnF+7U9BH=K&g0`pJf"
        "IitAdAVqpqn~HUk=k-x8H82|R{9;(<LZ(>@nt?5d2B(e&y+I#w;>!I&?zQXCx+y_#KrzW2^M#2?Fu>UNQLGfP+N6@PD%r%0i"
        ">g#|2yU*(`dh8ichttVwShvlh|9||7EBcyll$!>v~=`lGhAJsi8_DRNKmMi(g1tcfj17YQ7L0S@=;tc*=8nIAqrE2@)qVQU{"
        "bAFE<-Q7sBdqfJshAr9LZYKA9P<`PZV3sMl-1Njbj08IpEMI@qxUShrZAxUMlBm2uZnOTFLq<p6^{rbN%%XzKQec8I)ik!lL"
        "H~Q;cT|=+6&4`DEIeBUBc+w`L%@>LVO>Fbx72Ypy`&x>JSfR1xVp@fqU<VFxn|&i1igx1lX67<zLU?gDr2Y+!9;7e#G?-rft"
        "C!yeZ4DXO>DP}d*ed!P9TohokcJVZIKp<<g*XemKX6&9FGJ%mF~l$YFu#tbOUxl%P(YAYCeKKiXoF|$;eH&v`aw{;BL7eeMv"
        "6X7||BL*-->)A&*c>J++AS=x(?%&?U?X4B$ia^1hz%43b_BtH5QFblVYU>zH5*%N4@qDk1{gX=!M-x0)y^XbX7rWbK<g5U;s"
        "bD<3La%*^yLazHRZUFBA?md?dE*+5hTOC#r!5QyjAP(Ms>#@n=o1OEyeQbP(uj|yba}@R1q{jK9A&c6=i-sGi=y@t!&e4fk3"
        "xh=5AA^mMK$2K4CZzaP6Baw9u50AznJ0vgPW2~>K1Gn|4>8_Oox~Sz<B1vQ7j}zB<{zP$VW1n!Yx%$X*O`{)(*4<3xl*U;dT"
        "}V47a7>swNw*W|m}8BcDJPzhyDT;+TsWf0u;@Zzy&a8Tv#urby4}-?HSHyyCGeA8DcXvx4mP@AF$U)#dw|&zV?RtzoTMN1j#"
        "|+=7!Z^#UV#TZVAU4L}IO<fN!V;HOfJqgEa>QCFUa>lEd<_?okzsnuK&Kn#bB;^OPUK<NRhD@~E#vuGnns@ABXMh*h+9R?pS"
        "fG{S^?!z06gxgVO_&K>yDg$z-;`zjpLF=N0ey1%(XiB3~@$S3t3Ytg6g?X7YKwOMD640O<c?ptdtWl4a3>Fp3I!u!P7YszFs"
        "!@X<go3_OnaDeg#-()A7Ap~Iw8#Nm+J<B!qm;qI3`*MAn6M&<V1Q%G*{FlVr$5EBkG_xO@(>jzg2wROL4cg0VdkZUWu;t)?Y"
        "Oeoa>HX+$U=-3Ad0cTs5ioSuPr0XQnQI%sf3X~g~#GiNbECAShO-4N=WmTynaM?7+Vs}VsJQ_nQZcJ@Pqd~-(PMNw0x1xjZu"
        "z7LYeTv(Is<iS#UaTYVd1P37e{U=_vly4?e(5Zz0y&)UaVR4lxQB2tYnx0%$Y1xjZc0#IWQb$VXC47&#WQ)V&!n%or;*3x#}"
        ")`Iw4DZbB^D155%Ezd63vQ(hw(nURj}fQHb-_&5g43S=VYX{dCqkw?Xi5rr)7$IJVJBLziXHzM&oJLXlg!1fTJ7mkI;CONHw"
        "4r*e+no$6<0!dJ#%(ectxTEarsWS5Ci?R&GzK&*JA0cL6&x*KL4cISsg!s8fR?vxhmPsJXbPujMX%m>LxHAC(*UBvSGFvaMb"
        "Ka!vS&mq_ZgBm`&j0n%XL{W%quQ2#_d3C!_i&@$gj2{t-Tw(L+C40EQ_RbUqal){h8uNGBc{0M%>=!r)rbg|#OWg)Zzj=P(4"
        "Oq?r;juN)b}QEiY~5BFJX|=>&BQ2r>NJcxF5nU0}*pA$0Jnp7Mf*8$ot2KFHx=*aC&kmUY3`g4vvnGq1%oK3U1!Gjp>x5)*X"
        "pCqQ_^kSVg&1ly#j^eyT}yOvl0gxmZ9H3VH18ZXlR>A~tL1W-^JHc_I9v58aHQ8bqUQnOJy4%9wx>Gb%ABQvyXL?=ps_JK_y"
        "?bapAg3k6A~QURA2C-C~mc<Zfu*jz2h#N+064ZXn_PoIB+c4xvML|9b1lL${vp)^YioOL_6WSR-b(6ou!+sD_|zb5pct+gfw"
        "7nj2E>R)tFH}Wt-v2li_vZ2utM1k1C@LJ+tMd|{l6<6IJG(*S7pL`;P>v%X4<t9<{o441{Icp;rj^Qu>T@7$~a)DyOfTc3Kd"
        "MqN0(2wx`mwy!>{Hlf@e*7GT#tKF_K-sf#dKqCni7@B}(6diW#)~8oT6l^#w_GH@_f53^{htexL6fvuVjxINgmWFUSP?@;Yo"
        "TJZ=3r+f#PP{Kmwr@B7Mj&O>O}?J<0sI%J($xmOvOjZDByOrhNDUoXNnESC}B3~!7W#yB`Tu9K-5AxLlLrLJojMJu+-!ms$x"
        "oVw3Z;TbvUL1%`9WkpF^<=B1fg8JN?W`ITQVEO8T}HW=D?TE|{&Tp)~QKoO=kuBP=R9tepzFafr){JxnKk*f)1zEgZCZ1Dsr"
        "Vxax&4^De5ki|rfRSZNZO@X_xdqh4`PF1T=Rt;5i$E+K(e#h`PE$*2b?7Vh1<C8YX`tCpx<Od)+U%sll&GR)M5fuk~JZY@+Q"
        "V9KI~VYoYOE~HCK_GF~xjYH{9NO4$rQ<Rz&gh`Caybpgi64a==>SAN73`1Yw<m3yK%8ra-N_rk~M0*DX!88`0o?c$SX%tZ|7"
        "67V&bPMY@x6r6Hu+VL}D9N)j6e<}tftu-^<Je7DnhAr^DHJA<)Sjf46{)=ii@#*4SVSsXa9ttAXWc7{Gm^zgTIWKQ2?1m|S~"
        "}kg5&s(Tm&L=Y1zl6Iv9XqlJ`4rba!Hhw+F~x25@L_R4TNF<;iIJ_TW&-`?iP657vzst7d&nro8%X=SQ2wj7R9>!J5^GF2JZ"
        ">}pEs_c3yLN`n--pC%K2jcr3eOQ7&1L!GC>&3#8IBzmExwB8*aV;-73Pf`xp-T0(leJl`K;v;y*_M{O0;9E?Y!X#z+<#G($t"
        "8D^SclVrDR6Aq$E+qogj4)!}|lFRZ*<K+Y>78Zlg$d^d)k+j88>f(1*8=15^Cgzsg6CISe$y+?>cKUKWWhB!TVgy)}r2!GJR"
        "hLgi~#l>Pa1?B;^H@BpCq7a~3YhWDAQ%OJVJ1X=Z5}RHaS|S0vz0nYDZ-la0#bhwV?CCQpJh|A?6<=lX$RK%!P?Nl`F>Id3v"
        "_vu)FQy6-D2_5qbVE!*bxjb6*?cBnrw%DK876;_1<V3rk_Z=-qe0$VEXK{Diol<s<d$STLy{7bFFRv&2C3Cq>YZg`t>$2*Vq"
        "hLr;KgiLhyoL#Ofa7%D3x@4<tsY~`W|}cz6fv<Es(|E3nJ{DFnTGye-=iBK@eeh6i6{eA3k}16g?GNFuXkh-h8-?dYL1r4*U"
        "^|iKXZ&QE`6Wp>{(oI1+{W*wpioW|t9>W%~AA%Y)1~o9X?v%)VR_*M;Hr%B1z@$?Vr3nR+rK?O!i~vLY!fs<OiA7m@6<+AM3"
        "oGNdfya%E^8H*pr-_7aKC{zg`4U4QQDqtw??csZtJ*5>sh>-sro$YD0l%+8Sy;lw71h>Bi({uo~_r1r~vUXIXb%SNDCpjz9)"
        "Y1@~gav8asBD9h<N?{i{cT3~)%%?4NLrd2OmCf&1i0^!>Y#Z>+KqgA#emmtQD~u~s(Yic9Z_r7_Pth2kfA$I7Vi`AY+`@1e;"
        "O5=?l8x&PV@xK%`c?zO@f;nmgRten)R_{&QEFad)Xq*i$U8X{oThk~u{a9?s_Th36Fnn;mmf4kO*2ztUch8dGNn68<H#B|g-"
        "Ush{kiZKCzBYx!9?N@yZt`8oikvuft~d-iZm-9ckq)JA4zl`bBr08I1fF9@dT~@7~KKKkOWvZWFIo)G~S6w8Tq<Yr*mD|J3q"
        "tb<{C;A0cr-u{T`J00(1I%E_6{vlS@h~814m0j>?>LA7k88v=pPU&_6jj!Afl-ouH^18r2$h8=KIA7@hV&)aP?6kIqF4H*T$"
        "p4M%G@ln`-$u446e6)(F#1h!&4K7S+`o}D3Zd`gc@9fO_^J(w=!lVX`2V}M6TkI)KFu>0OF-rf3rOis=)4OC2(JT%2ctmOgC"
        "hOuB)p@YBmJHLa@$@j5$^bB|Iy@CF)hadgfcd)a10}r=$P>klNX>;V6ITz>PST=(36rVnSidLtMw|1&nw=_74f?zU1T-2pv="
        "0q{KRN&RhHK=9|XV3PbMmjb(cX4-X7Xitw-51hLa?7P^MbRv&#tFwSW+Yadf|}77mJtZ!RvWF!C2HCh>MPsOa|YV|E413(^o"
        "_L3@MjB<|5~p%@!6A)B|x0xuWH4Dn`7L>1e0+OYjsLjJL0c)uzxIe5`=ME-7Aqam&&e;h!{D+K;cTciJViy)n!Mr`3Tug10O"
        "p5m6BL^MXcEs$@L1+@Ajp;P!^hWEH1OI5+LM7=aeL{)eOh52m^7GVX6SRK?(!hN9c_QVt#8Y3i6EHA&;41+vPkQIy754PTGg"
        "COcf1_g+hY0dJ*?-Z%OxXw7-YjH+Lm&hU9c|sk{-z6c$z*RV?VSW-^d@$>Cu*_|lA%$QaS5Y;?(mlOs)<0TQ~VoSEM%6bdr8"
        "=SIPzbT(ry9Jx5AAVo2|7)t%Kh?8aK$QdOSsvGO;DWp7~3Gti}JT&S9BXjh0<4qS?mdYtFBQ2ts*{TXk<2VIqIZgg=X$+B1Q"
        "4@y4@))@}^ZlCoA!?Pn<Nz{Rp<HjEI~c$z73Fw{_VN5>+#1I6yiquXKjxS@6oi9|$bi0O<V>=oibsO{@U<FwLnJfWPLOYuBB"
        "7r@eTMrF9*EM@4-$;LAT7ugA}j$^i(Y;?<ZT@a$CDC<K7*a7V89Veh<vdOd+cL&o_hc2b05Ws_9y`o!;)AsI=3+^PCWXSVlj"
        "=Q2zIlx38MZ4RuV!Px6yt2V|a(p(ah;srR{|`l*lc8vA|q2Q7)z<JBlC}Pr`+g1v%eqO5S;llj$6tfhRFuRnx}G$||l}9USi"
        "+$!ov4xs5za3dv{G5fIr~77etu;lw+pbAL1!)J!&P38m+lk|SdkN~{R!KXv!w=9i8x#Y|Z89051yz|dp3h6S&~=CFi+{J;FS"
        "*#1fpFRmzmC$2h^*PJtU7N;zJ`1%h=GkFa|R!VYB@o(@xRIswj$hQR3j)!<YfvRh059aVmWz=GLbn?~mNXRB;=`9>bP0&{6Q"
        "F8B2`Qtp|Gy;j|aCq9nWjn@rq+mEsH~7KO!_;Rqr6OFjYPE*Rs4K-Lxw#r`W0sZ<f>v>aOOz;~SYBTi;Mu*BHatT7&nhqRQD"
        "pg&+R|JvT3)x3$cmtBRG2ka8A^4X6UOJEpKn%tU4LXqttioTqI;=j1=mTAsrlZ4#=&en`1<o}OXTaia`g40?E1Ks?<kRJzIQ"
        "|nsdD9bk;lciGqo$?+K~#1(&tYbL|)%S%9#kU_u?hK{NC!%AOEt6qyn8t*lW0-{8x%!+K`aP#&=iYYrhPQk}+vI9qC>Tap%?"
        "!PR@_u<ZNtiZ{YFgdsta1h>JW&?Zr|K{%nlrFGi9Wv9fB5^-izbmUZ|3oxAw(qo0Z*@aW|}!g+%28@q^t8Fn`}P%V^kM9$N6"
        "idv;6Qv)_A!JO^|yz&)^1mf#pTCS|oj0fwry0Ygv#iC>&(?gAXHU^@zk(^LnI3*>*glRZ3CGfo&LS{UVnJXIzw<>Q{u(7d<?"
        "Ts3Wj*6nAqkW|dwS#LIL(a)TrMN-S$=U4-hnD;<T6@GgGc<t#(>OE*RVOd`*WdfWk8$tTF0Lw7++JOS(i>sZtw3SY3~hbbgi"
        "8KvmPtw#w<-7Zcr?N|r8*3*001BWNkl<Z2&JI)y)i6BL-*<uj%j1i8R1rK6$M4XO2I+@ikvu2fB|++1>F`dTd3vnVCz22t#u"
        "rXp5f)WhvUmBrh$S#{tusFW4np{!ye`V=?#3HHw*uCI!oXbiENeO7IWh7vG?)>_I3r@ZWVXjU37;zm@BssFd<$yB<bBWNN5I"
        "z{zO7a+pRtrinvuMU{zJHX{xaO5f+nyctV}FJ810Q#CQJc2be|)9^SiywUU9&dI>p(OGhN~n}W#s(+J^A5yLs#DgqJtK$`dv"
        "d3_S_b$I>^2bUL;M>iRdaC7&z45kiGF41UiiHd_4B|B^(b#qjO1h(T~>-HVoc=I7z(;=Si9|(kc_x?LjlswMQ`>Ei-&g0~0A"
        "5I=vUoF73sS%?orjMdab5M4i4i;J-AN}N0Z0+2X?(OrZPjT<TJ&C^H9K29+kaIX1(}bkR&VkPNyjf$8IcN(Ig+dag{FcfbUe"
        "uH)``#2gTRU<wDDxP#ybDLw*jJ;h1Gj5Ml;RNiI7W%SLhQU|RKgJ*)X?CDmoK8ATgWFG>Ny*C*4FUO&L-a8UPEc@p*9WhD|h"
        "eVYqxLXMy-OHZ6FwQpd_>#0dkb-%cc~HhfSWU)sPupf%r&qaiX^v-HLNL#@!GFj08pEveRhPW#PZPyb$k|EK7t?x@1_2|Bf#"
        "k8m&JV)xiag3ZxukMCNoCrzDvjqb(j{j%%afI^t_(DG5rJfr3qv{se<=N5)#^QVDF*xG6ED)*F(uMZN=tBc@2JBT0iu7l*Mo"
        "MHD6iOKXZD9%{T~Xc<7;6;snN4+4o8a>Z|H0Y8cG{O}M3w}57|DZl6BT_mw07BI&Lr^w}s81%=Y&?SN2DwL!cp`YGGw<EkN`"
        "qVH}(WTpTwTeo;iTcVaI{gv)Ll0N&j>y#0yge#fsV+|7I3~RQ6{28@Qn3Wfa?tCI#G{Rg425zPifQBV7kfB3yO8V9A9gV~dX"
        "BHZ^ET#D4w_X*r0Qr*#xQFIAa9`4xe)Zbp~Yx_`h9%<Z~h;A{_p-dx{tqyI)=De%b{s&Ncvr9!3?Eb4r}#>AZ!<Bm*@`%63p"
        "%7=%rN>0R>Sqayi(foL+V?n1<rtr5iRzgNdk}v<PtZJmzE@hcRZ1t(rziLi+U)tzRIdZxj`5%r)hGK>{HWPc|L2<KZ=#EHGz"
        "RmC77b<4$(Fswtul`5*#e+OjcI!AUENN~wtd=pTIz2b0HW_a|bAOP{v(h!g^jz-Q^EuF{>H{7ag`F2xWWf{7993^#UiC>LzZ"
        "d;?KTRj7gE%Q4P7bBw1PX%mH{T>{7FMAdkml6%8r<ysX%A=*ZCH%U!oS)uiYW3)QH6l3HCaTa@VIYO^96>_*+HnF~0lQFRu%"
        ")}n~W_=x7Mhz#&$Fd$qL>mRoF~t0mjVwn#RQ-t+2M0Ms31}EgtBlk>Q50l6J}SOhj?hdtLz%K7C_^bT4rrFbah>DE!iJ4u-p"
        "<J@CnWlWO&B?nOvB(htH3g?)aZGM;AI|${Fm2(yuaeEpZb$gA<aUQTre32a@;7EBWYN9iUTf<Xj6y^CL4H04bjVx#UWn@`4Q"
        "$)@_7jjuz*cR<17%!t0ftR=a_eG+`hSkyA?wU7{Z`D{<EtNHdY%b(@1<g#l;}N#!6La3ZsdSfry!Sj3o5~-~9IPz^ym%^vUO"
        "#$9yexL4N04ujnxU|B?1)v67_eb=Zl>h{(u&y?OUrxAv{Ox_i23dX}CUa)=>i$&@HTfMh+%fF5K(@SEUQzQ~UT3>XFs_`w!n"
        "_{D~x2ND)3lF)EwI7@d=cURZG-aYp<GWN(c&i7|j->K>05M%(|b?eq$GGqDw?>paF0$-X8KKFz15aqHhb__9MbVni9woBrmL"
        "jSIEjc6T-vdT5!RJen{-A_M96u9V}4RC319R)js3%hH`ni~3@GfXD~RLdL%E(O)+?J##85iRuxec7K%<+7qOSy>E*V{B~h2x"
        "qf9=*sygF`q>(!3GY3GBUH_Sf0hqP!O|np(?^T?s3HS!(f8#tu;j69N+rJ*Ku@kfUS)!S;uyFFCm*Hcu+(bWuyrr`pgKooMs"
        "^zyYL1RY_4yK7p6wQp;W@*$r;Mks(?RtuHQn_u0VHvtl1?28}gir1PMxos-$GJE^H$<bp*DKhsOulymA4>T16-TY}z=IoU=i"
        "9eTHM8%rp_tLrc>nL)b26(I5A*&=Txztz*s3qek1FjD@%U-rvW-e2LTP5jy<@5AJv1__1)FFYQ(l#u`l95_biov0jnUNWP#h"
        "A}h|#dI>vQ6@2#iKDIa4(b#IBz%Y1m6m^8eY+Er3dWgjH(JD8wQ!eAbynF#W2EKLs4l<KI%F7sbmJ0{}3y@?q@zQE-tRvHiu"
        ")A5uUd@!vEpkIKbt6y1;Fuy<B5xV6vK8^<p#=svPGf0^(t?#OgQi(41ngQ9-i&n9XEDRI%SOIvVA1ajmm)*&DN(&}<hn#}IK"
        "jb52M@b1u)BX*JfuGU=pGIZ4zRtwEgiwh$w$IPTC3-<w^c{2PU1Zs)AIsVzc@NWHeW~4%i#L;w~#BA#SD*k|MBTDs`WMGiWC"
        "48k+lnW^6UsxcPz8`{fj#yH|B!R#W0G(SJn&ptR)L_!OCM}YZn{UCWf6;;pb#H<Mutg_r@K(d*=p>*nyTr7|k3}p+0+g3U5p"
        "!LQ4pWoAq^xsId(VrVdf!72_B|w}Zi1ge}HA5!GM-Ef*YSQ<@p!3Tb&}R4zbto+gYWptC5L&Sy%3PPgw!5n~16ij}*!IPH^%"
        "RV==8&gSC9zw`U}H9Q!oUdb2LxGxIDGl$(U7etyPvh$^KjteSBy~R>qREEqLWFbr5jXz@`JvUc~I)~$3Zu~?R8SYNBRZL&YI"
        "f>jLCu}&H396JU6y>3#SuP`aG}{y|T&>xZ*EscE<r~IPCl_Zci)vOWJn4<Y2QbK(;+&tgEkS4aKAD;5OvxG4MA;|`O)l()iQ"
        "#+>jU!76Dh%=#BFsIil5{y&9N$VOzUs!SwT8SmZdyc|c&^fOn=ch{+CC9(8<mSJ;B#hH?z>_+R_O^|0GI05ERB|H&@CI9=fR"
        "$y;ON7@K<47_z+l9g>j>f+_+u=R5Y4iUWIDu)`ya!3`WXt&5sH}!YNiRkA~PX@mnzXL0xHp1l+)}uo0oIQ=aZ<a@b#1qQSJ*"
        "8nC09~9T_!8mW~DO#i`m}=t}LB&@(H>A_%bb6Iqi;=qGYS4kkBF=1-C|Om2s5DIQTe3Qz49xTA8sDafd7#4Ds{m6k!wlnOMe"
        "QrHagHF)$T;z(nW;6;0iC^BKt=+o6DW@)=sK;$vDh9<-sK^p9C7U2ak&W0{pjRG3wB5Y#;*N<@8oy%+H8sx^2XeG{07+_2!E"
        "kU(z%G%53Zb_%tMT84`C2Xx_MJ-DoJKi_<ACK_h!3oyao6__sQ`JDkIdlTAR9Iw@crCvDQjl;RrH|afq=WkPtJvsX!NJ{oQZ"
        "$OatWGpmof?JNyee6wkmGq0lMFduze@NzKL$LHJe{W)D6~nTOFVe*rYKqZG5LoqCY3|9B>&2vUnoDn+|6sDEfptqsmS>Jxyt"
        "iUWm^iOwlcVV{g5arDS{PZO5{t%t?b>U090SVakcs=eGLj7lmCdwjOYc)y+wkOURilaXuEtPX#l@^?!*^wC6Hk8b^7cv{LxV"
        "Ps!1%95?rwu6MGj?SubGaELqDoT5DKaZ_0#+`}b(rN2k}u<r_^n9)(*8-hJmC`QD%Y{3ASh^bl{~xq;)OQ{1_|BOaQ?s*ToK"
        "O^WnxDTjWRCfy+t5g}1AujA^q%h=x9#p&rO_Al<?$3Of_`Cjr}sVtl^x{w8}L<o`pNwunKl&I>ZjTQY4gSk?QXBp9E$MC%f{"
        "@jOMVzXjn)E}UE<)R4ScJ{8o4K$2qF_L8t5gidcO^UHWe=7So(>rX_hN%ZAm#RVoF*s3!1)sd+d=A6G7+cK^ynXX+WSlw1hX"
        "=AwA_&DLpJe>`%t0ZS!+1DCV8-b5CfM59R;epS23N0K#;7|GFl29i9m}eQ@n9^%pS@}W7aD8w{suld$&AYjkuwc(bSUTxK?6"
        "J9GaPtN;JXWnLYz(_nE3@RZr4z$WQ7-+4-#=RFq*Brd?2pDVv4rJ_PQmA(8;qt5;MZjjy}S^@fNCf2rn3*5Sl120u<(B*wGN"
        "tY#<g8?u#c#Vi(nKzAe0nGB+VF7S9{1ponTX^ARpx-p0DFV|%lK3Z>WcKw=JLF=V$GCD1s2%oDB1A&4TlZXlaBIZkr3QvAC}"
        "#M3F#7s3H~<$q(b$YE8c;9>>AtHprOKNoBUd<JHM+Qo(-D6{cUWsmW}j6&t6>^b<I-~Mf^wQ6#cy?A*nDA)dlU6d=Ea0AZve"
        "Vj~sxN+l_a$`3O*xkD#g;}oHz|PKwqyy9w1J&UihqF`Zc1^lho1qj=^jXpuiHbC#iifXv0c=VL`zChQTX;q#S`@-{CI}}Jly"
        "h0p#IT^r8X1(cMI>&FrN6|^+6D}&K1@qCM|!yV^9ka>!y;Olw~}hKOwg!S5gDd<*vJAVfy9|tPSu>d3pb4FLx!kE3_|Bvj-d"
        "o5c;B*UVNu2nmxT)d<ier|^C}mR=bnG(wP0bvYgKL3kvCZA`GPDJ%O&KiRk_|8N!)yo+<b^~#xW)lEh%O&Svu0sf`tKNd2(6"
        "lWXSvDdteqI7fhNP&Pi?$e0hy}jy$+T+`Yqy=z)!hwh}gdnM^f0E?V$yz=>lxMvOp4y@qVqjGFQ@N?E%sn$V~)bzM{ov@$RR"
        "Nn=+^)8YASghIK3)<#o)e`!%dDRj`EjIfvh<yuXi3l^Xh1F$gQwc==x1s^v`HV}<kUEZe%B-p{PYzBxfP`om<vT|-E#v_W6S"
        "dn<*5WyvhRyS<9wj3kU=ZvIzZg`Au`uSh|2=z%8H%et(U0;Jyt>I|c#dy@k&Sn!ycZi?-@XwK-c3}rIvC^m&Edpp_OT&V>P%"
        "L4-+PHbn$$jH{VAds(1e!Z@El@_t5nSPqP;T$RBk~zCIfH@Wx_F~e{YtJ~K+iI6MEri)pEz10p`S$ppJ#6D3Ps7WTjj`p6-J"
        "$!iOM#*8Xctt!+GK~*97%DB0+z)_jd7n|Mc%8!!hh+iC&*gUjR!_5No7DXlPZ-m>WKN10NcnK&p`|IYIhPhjSEiI@ao0;jYm"
        "yaKPs^;<!~g^|MhB>l*r!Aw;pThD^R71y)9<afXLhqmE0v1!$rgHL);@c=mFRVSk23Z38i@K;{uLJ_~e-&r%M%D(YDLnbcjv"
        "qIa38<8(SeuhU11?6y^el&B+DF8gVrbbb_h{(PMu`|&tmh^0l->%{r=NZt8)p3@@fd_iV0zG>y)&!2T(4f*S=E6yKcV?@s5s"
        "t8L9z*I?^9xHuyTAHUd`K$MnjyuKrLU{KISxb*EI|p0?D~$$z{||m2$tQoZnn9|4hH71Pu72s|zAEi_-)LHbN-l%38{zS%Kg"
        "Z6^H^kW6^T~T81&4XZGzM0cW0Zt~rZd?4D_?yJH*a5;d|IM12hU$%@5+`GODAW?LJy!Ih?&Zx*+7u<x8C^*iuWF%wYGs?Z-A"
        "q-Q<$d(i6WyHo-zt%d8dkI8Y9!PhgIs$8`p5_)(t$k`-zmDgVPXIDi_By;SuL5Wm)$)A>!Uf<+A_{fufMm6@aK2ebR{Vla3)"
        "VUC>ajRpE?>@WLhj>Sv$e>Xm&V>Nhraad_63pUG&kPJfEC?g)XTbi^nW7SJt2C?kT%=NQT6OQFZ+Hgx7P5+AkOXl89RNiFdL"
        "@gOTRGLOpHC_%H{z|pja&}Qt^A+CMx4(5zRG&7iu9kh>6F+A&|QLJL4v5i)tB5lK7t${onUPl2G-0Ns%#5G#zHhzR=YZHFB6"
        "iNZr+U+TD?Z$=_{ahm-y&TJV;w9eSsKOx0l^=8_4yx5GzH+0aD))?ufA-(JiIW2dfAQzXxUp+sy%-^;hgY&dg+4peHj0ZW2B"
        "$AXV!f>|MA0`nI6xL5^m+v$iQ5c@WlmnLj5BA9&CMFT3{5O`EU0cI>6t~zicrj%F_C<q!MYZeNh+9H)G3TdSp~wTr0O{KQOX"
        "x&Jd)!E#k3aBdu2q(hmnrfYHXp2b2|N^9Qd%B1suM3hQXjG$QWhF9DnkMyz$0uDeAbf$hak6k=HR8`O@W|o^-`0#`kH=s7s)"
        "*>(PN(6W3wQ=p$cj;H*tocU?F=jQJ6ny-vs*LR2P8#WoEDw5M?9Fc*|7=kdms%cz%2*j-;k`|(5cJ7a{?8JhV5in@lUpWVfN"
        "t1eYPH$Ho*<JQG1s8kzb+&UOdq)?iWXg?1`9?URpj(h0pE`jmf&^RhsIhm&<U7jc9ze6-|sEh?y!Mgk!`f;%c;JM+~rpAyg#"
        "!`fWU&n<`W#TEGPwFEioT73W8aY6gi7e3-&W5R~b!Qlpd$35*Jv&9CQbV)Vlz?p`XCX!cH{>;N(H#s>A(9X+Fj<hNr7RlAA!"
        "O!Rtx~{nJb~s!g0AU>yb$e)Ua&h#s9>}yIw(uw(D&yUO%#HMiY@3;v1my#<W8pWV@HVObjx29O_)i9B6)%tO*RLPJAExg9J|"
        "mnMd5ZV=L<CK8Uj7S&>zE30u*_JFEirRLr*<&D`c|-WYov;jhN!nsho==M=~U26Jcb`OBhO5$9tCKQ}TtlfKq)p==H@sd7T{"
        "{=uJm;p($JyO0Ze{mkN2Dj{69oeuB|#guOTJVCULZRI?_UWgY$dAL1|n<Nt$9_ZWFCMAclNnX_OM=wmUaFcc}kBuRi|ULqkh"
        "8C`Y$5(ZBka}``o#UnQeHdYGFqD2J_N)s71$VMFz^-yM|d`1`zz=nwk1(61hLs*vyL7cyP)eNM?*Xv5Z^Q7-|Q%#E!!R}V*4"
        "L9<C`#=5nuyz)B+`WhCM5z@U%_25hS-dzVd72~10Qr1~%a@zzbR*0rF<!h>nRyh3aE;=q@8p#H6B6=s^6ZSeJu%A^hkRPrlx"
        "?hUY+yW@;>EKQZ0|PF*fenS`bB85i_=ra$C>C2LVWa#pP@Hl2X5o!q%B#On_G3%>qV@sS8#eX!F;Aj;N+XJsH?A+Q7Kn(dfb"
        ")syR<Z1xqSma`}Fav1~q*iUoSphKhgs1d@-9IEVRxSa_0-S^y~RG>GPi!PU+XBO?0Y^On+8dSe-A5zU)xEGG!8cUWL7&7=>t"
        "@1kV5ZLlNs!e%Q)$Ewu$%#Vn<qI(aRt0!zKVB|iA(`zSA5^hn=W0gP1E*Q@1K3W0>{{_?R(i;!oX#r1;RS+0>8Xp+K^j@UIR"
        "!sxq4PX#+~;nL+Dy!-xFaQVtbWNfws84Sl`G`DKFaA6ni&Y9SR?(OY~O+%l)mR1IvJL_n7PjUI`B|&yel`_r-Jv?~yM4|~fe"
        "%6__8q@xY=GzLK=(o>=ANuaQ@8ay`OW16@Jy)_Dm*nm0I%cDxOh34xF-3(<DY>0ox5OY=*QD^~)F+HQz#}gZDsE{$LB_~qnV"
        "DlUW6a(Wa)q+Q-&vN47cXAOxg*s?VwvKMh<^OYlR~yqD<d*PT2#wDK()J&>uE*~9sX#HkAC!HeC@_fymjRgW+x|77?!JL_*^"
        "qh3whgOjJ1j+BkyZY>PjH0@a@JLYKD!TnHRLaQOKjzsvz>2?h{L`!h4rfm~yFvcDpagps5)seg6(#`cuT?BN<VjbptfZIc%="
        "yasS~QQ5=Xz=KfX<z2OW;-7!(VjC`=YS;YQsQJmM0&jQRQGwg2AHGhdHp1~`R(Vzbi>-rWjOk^CnoV0;i4?D>mQ*VObd+Qc7"
        "Erb?%Vm&bF^~A%-Ci+5eAe|$xA=a9C7+DjR7KwX!z`V7X?(2l<H9>YLXJ%{yHyYkRJcwYhu%oJwBP){kx3)HL+!@IDghXp1X"
        "x!|bsq+fH7J{lgctY)!2TKBVXD)vJ(+^Ro7g5fYgy0y3KFaG&Z0&AheSHnbrze;>ELQ6%SJs4F`1EN<lG{n>Z`PY)Z!sDxb>"
        "Z`8r}90*pVD#&!zYp>Nu;k(s)%Bd1YZ&WxiK=rq0DidX`;h2TEcEK!p*y~wJiwJywgMX`2m9I80)nfu3o%|+ZXmRY@dkRu=p"
        "87i4gdU83RSy8Tc;Z=?qpr4=YYk%9s*kL8oKTRi7m9FoR{IDu_zNjK)=0s2sJ^F%L&6L_WxG;r33omI<8?r0hSc$V$f&X%WW"
        "1r^r~^eWrz)nBo?TufCUS97kOAUGrQAz3~KY#N+`Bwe4*Yk0e<O9ga5H5ptg+p_hf3bjLA@6(%ffN=D%@^u<riS;p`!6Ap{`"
        "gf8w1c^ne$S}c*H7{aEck^E{)$i+_VOUKQPA}HFB=_=KX9Es*=rmD-IB7;XPVY{MYBO(&{a_xv#5b}>A53~7LelIiCDn!W!M"
        "fgOyNX|=W9$S@h`HZhgtQ?f=no32U6Wg?;2qA*RqKsAxGQONSa04G#YgZMznZ(MIiDRE+p_EMIRA?Cy7f_hNR9k+Y<mL576M"
        "iy)?{zUho?!p|>(GWTL?F>>)-k*P5sK3e8fJo~p`n@8Q8dM1LddF8ATdRPA?@@xGuc)UapEXVjf|v#G&ICgq%*);ZJKIhQ}+"
        "$|WJHd{?{1+X47fQ(GA3i^t<yoAoNdY2B#}oI_9hj+CVdOleVHoYQiLT%zEU(M-PrlHDT0=6=4rv<7!wR<k1-8Bgx*q!@S=h"
        "vXG*tZb0lkn1#Yckq2FULuz`WI#F7oi(v)I7T$&h8Y2QP1!-Osl`BNmZi6x41-Fa`*YQuLKc@|;GBHvh|Q8O@XYZy&bE^c=c"
        ";mHe%0?4<@2-=`?k=Cj*QYzX8^4W!~UF6U$xh@NaVTs=wQC2Hf1ucW@n>%|L_PQ$mY1M?CM-kH_EvC*FNaz18EmlNyv|2aL7"
        "cl3GxU^tW_k*&TNY@L|BCR%VUbFMZ>xJI0JLFkh6@4ru<o$@qgJK}{UFnGOSCBI4ihmjPd;K-Me#p5I73u=L=TC6(V;6ay1}"
        "x;5X);EqPhkqMed)k;^^dB)Q>NEKrDJ0gvO(eVqm+ykm5>)#tk~GUvWu(NIofmZ;ZJ@jHak=b@*HG`8Sw#)mL7)FJ{~-NDEr"
        "pl<vkIoJ-Gh}yZaaM_{nqBYfWtK?qcK~h`@;1pmYHsm0%H3$*jwo#+aedo#WYq`!a4D_Bs-$R4vdMI>ftgzKIV%{)J4HB-lN"
        "}Zi(j07V2wFnW``|IN^QE_esvLkx}S4qr?mg(+Q2Z4LEKr(}&5_$DrR8{<YjI;)AJpd>OL<i?MEr`nw09)9ne--i#Be9WL)*"
        "#QhIH60>HG7T0(7u=G64x;@kw%NPbyR3>6o0730IaY!;T_IGw=>XECIuwJR6TBsm2^T_!NcoPSujDajK6sI_(OmVtIBX5h-q"
        "5^CpcKISMeeZqzT)&UMdU+p>auqRSvKATatee=`%*p6Afy$Akiv&5TLx%>ns}C+`4Ux^BbOW5VLktI=5Ev)(0A7;8N6$Zn)n"
        "4NF>fgYHxdkI~fcX%nJ435p#_2qSk;@9)>39z6#S+fWPEe?pp|f)*@t$gkz!UfIENA{S#^V`@85^aT9;`UiHz{KZH<TGU35`"
        "+|NM0SCNQtP}xOM#o9RD*ZfcjlJ6Eg^$Bw`!6d>-v~TM9Bd`-tzQM5pk#GB0k4`Ph*T|I*$CG@Dht{nl;ql_3Uj);Sd!Kg*E"
        "ubSA2j<D(u<&Uy$K>txo@=}eGB24>Uy0@XTBgk)i%P|U%ja-u($s26tq!!fJ#g_7}Vx@@XNEhiliA<Rq|NeFf$U%+DSA{>vT"
        "$h-UThnTjzxOQP1*Dqei_IeBSP|nvI=%1bl=Zg=)GECr)rbv9w-ZhjhQ^ub@MGavn(qQIok$}BcBk!aH4k%e5k$)t?y^Is0%"
        "?6c|<eK@B+;AK>3MYxmEsfl$l6)-{Ug;*AqG~+O$FcCbak1s*Eh<k@TbkmNMQE7FQozQLzEM;wni&*I4MDV+;=o0#JD*}O>S"
        "NBLr<fHk1*@xCvj(4WCvhOi(PT8mZ0-urFkh_TX}2pP30`x4o?Q_$)v6Rbtgpjc`sh!FSdgg7MJdaT-o%`;XUCBdEJv(F(^w"
        "R-klC~;UdX|$XJC;RFms?S6GT*FMdV5>kmyT6`iSHeDpeKJ6UFl26AdJqMW}}(Ys#Zp)Um4++X-f21|b}Gj_u8@6*>fwTI*T"
        "GF=I>z4+i(LsAHk#Ovge@r#OH|zt<C&e6Eq?Noi~Vc&=!$$pS78&^vyKT)B$+Vv2j8e2oA6=Rd&aT9X=bys^6hYp$WJMaXMh"
        "EL0#j37bpuxroJZ9Bk#4!KQqkyefs}39W$l5zQN;5J9XWdiXig4cLv#fP58y!)Jt}RMLseRRbVa5@MK1giLXDNGfNzJC%27q"
        "QUE=@)VIt3xo6Mm~4Tof`p4g`tjV=(V5Srh@_(U<;xD9J#XXFPnT$J?4nSx@$6Y2jcN{C+f)X#_*r0SWmSQ*G|(G(;$r^dc@"
        "L5)9>=(Kbq(MC;OlsHFu-VJ;ON=0h!}W3$|#RQ0}y#wqTh+|ix1E6;QmOA-x!jt>5R%!O3}UTEfk8pbrRt|l4^11_64-Qk^}"
        "S*&Wx%v4L|?z1rDBffr!dYr5Zbn9hBa=g`I;MP98q|wdhk?jGecANYB~%LW>8#=5_0dFGI}Iv1D2xzjE4NB?8E1e$HY4Hz8x"
        "`GM|Xb001BWNkl<Zp{~EWo-z_W=SlWA`59_Vs>a>?dfqqWjs0~;T9C<Zo_NS5Q)wo+PI1D*pHX1U;0itb^5d6(#}_=cFA@#7"
        "H;1u@j7dc~;P^fsKf4cPNx`r%nGbQ?I}$Egx7)?D!>71(>5>>Q_s0Wl?d}NWWUaL+i7@+Du1MoR!Ozig8&!I!6)R$xx^hGl5"
        "eJ0?g)E2O<X$gOEtb(cK1QQn#YVj@ip_@)A0n%1c;}5<c=F(ZLd0m_w1|bfOweJYSr=p2e&ETzuhLMs_W{1=NN~56E5hTxS1"
        "!VzdqUfpO{Oa7n>^GUL5)Z#RSe~(RS`Y@B-@l+XS;yGa46!2a<PnNZ4K|;zJtNTX9y=_=yMP6-oA~|$uS<?`yAi@&Iib6mU!"
        "{>k*vF}pCI;KnB_dQMI>~AC&vfslGQ_W2gh(nQ#ivZa-0Tb0(j0`xQ5M24Z0tR8w9-+$${rm`^MMb!}MYgcYp8zewaab=wcB"
        "&xOl0B>o?Y*MLxdu^-U2ko}D;&@URar&P#)3cpgUuIwrFPKD#%-%QII@Ckck$dosn-Cx=K93!!%kYWuR;09Ahi&mF*A_$YF!"
        ";0{DeKX*rBx`@?CE1M<xl$G{Eb;nUC*_BiY@+1=t@aMEDNCZXW_{`%-fHP^50fRu06q5Dn?IImAp-KM9?!mH9vG{$K%4t*b7"
        "}@L+lTkET+2qrQO_V1qE}8IBkf59^qkq!HTD^vPrHnf_Z%aV$;mILB{pe$S@LRtvH-i_Dz)8n*T03ZnLOMuOJ(5GaGlJG7xl"
        "ws7wbr&}Bc~hxk|Q3&M&Qo{<|NmRo=VIlOE*gLWe9UF!vL4Iwy?difk&Txf*1GhV?G+=<mmz4yt0R{y>mxy0xD~V$46pn$j+"
        "GRQ;wL4HVV(nqe-8QYCbOo;54C1Es)V@rBK3py@}2BHHmy04!WW^Byz%qhUcB{mx~Dz82%eAGi2r+DHM(4ValSZa*|OpW!o!"
        "wKOG&UqlxtMJY?*f%e@K|=h%&8O!4EOkinu5!9pf$W0^4!W(@q|)4Nh!TQ;5ZbEvF0kS*mf^&Is3UCiS^0>#NYn#>&GG?0H)"
        "DOFL)6~r2Xyd@%l9P82mn8iR#GqISuaHBa6&*-h=qgXD>2$8B+j<gRC4@Ege9tFn`?A{DFz;ZlA%gAD*(gZTDnERFr1z5S9@"
        "WJT#%n=-+br#8$hC(3c;~BCb!9NScikwblm$n}$(3fW{8@Q3n!N`&q=ShJ=L`x!o^o)?Uc~G*=XXB`SD(6$~d5#;z4?vt3gh"
        "<X*13p(&w9-n08K7J^IL5N|1>U=L5htBC9{%Ld&~Epzt_QeSuq4pB&c!tYSVV~!Po>2wf{0x^?}s#`S|@I{vH}pkmyRG#;E;"
        "z&E*PWKV#U+qJw%k4<7md#hzgHS;;LZhsF~bEo*Sa$9E=L_e5uB@;@!u8X93UbI9lDVB5G13Hnm)k%{BEMTNPpHSSu|oC?6C"
        "tQ$|PKUPlz)KsPwXJakklLPEt^jAAhq4@8fa6&`IX0#$%(ODXc%V2bIk$*3kiPfIMr808W<ZY&mPWnv+YLK%y&$yAsM|1Fly"
        "$@45m$ztr#A8iSH$;pC_TvkJ9sMX6VWH@1xVt_&$%UU37#q70Zyz3?=W=wU6sY5p@YLjMEeAqy8xTkC|R!Hi3bnHBen4ZfoL"
        "&(x2J%=edKSj&aXZ}1AmLg(l^ClAthMrSRna#>|O^del_?r||yoW?cEB%Q=t%!`63x$*sRhEDG5~NHhGUseOL=?bJu3$BeGS"
        "7#fD`a<tX|1w##S42yk&qGos<}?TR$a9(Boi{~WQ^S^c>D|bfGUaPnkGc+l{qk<9sbH<#X_Z?Lku6!Up~g}g&kbGc@+;HJwg"
        "yA$kFS9&%K$IwQ}LQ*t>WMAAkHQ=HUW^{sg*i;_;Is9G`Y%9|{%|45uze1SL$xsUl}ny^jnua=<(fxn><+Mn|Jm!qsb65V&)"
        "R*CUD_Os5DY6KObo&lLq}ncVIqMw_bFC5@Uj)a&(EQxWcsq%jq^w+9i7#R8>l7E8;3Go8rV!^?2t!bS1^63Z45=crT>j(CZz"
        "nVKodLR*zJc#|3GW)5})*x?da*S8RfVVjGXP1Yhoy-@~HAb%Mkle3UmoG5Vnp*^e`S9A0hF+Vg6Q8coWe_0~m+scY6Q}=zjz"
        "XX+a9K`bgZV;n49!OFA?g!t*&3|$Oy~P8(^~Q$iR3_6HmR>_KXP|RB0%aI1CaYBg8!Z!VT)?B}Ar>AL;#MRdbo)L={W*?Krp"
        "Q-WRa>wNI{x`TeGkrfBA!}*{AbVbACK-Mzi|m$%Q<YD2C?kwx}s{xn>Iq-5KpkqU@UPRE~9~#87yOtB6VyrN`*ci&KNGoinF"
        "DRD>(}$>f+g+@RqpAZ~-rr^6-;L!c6(hy=q?QL&f+N*OA2ZN}(WKvxJl9EI}7IrJ+Zbj0iI%^mEZXmvOexP*~*#YO#)cpWc("
        "`lO=Nwc>&@?Qru~7+3ihnbUMI@PTH_xXG@|o6bnseLe^>mv9_a;D4uw6_<)BV$72zKFjNY@T0=NL!Q7S1G5QqwL<Xqn(==S!"
        "yMSx^`#5=U551!kgw6!@yn*k$|2{5mZ6Neqnd3*3iNtsm3d})NuJ;`O7?v)PKECT9@RZXqgSDx&WRwrpIphy<K_uy&qb&Z%*"
        "*g&;gMLizToq)#hYfaDNep+&s3b?o;Y4J7H^51^EBSpSXQrE9`dZR41Q(z*>Lm4|N*7<9NTtpQBO7|Lgd}GpB+8g9(H&1Q;C"
        "<KHKyNs}(ep<b&BiFNRk6OeK}Z$T=}>~>Db>!`>o6)cR9Yl~Q<k8vO{LnxoZ;R5Q$Z90M$tgWzzK0U7{SP9(CKw$0jW3%22("
        "XM98V`WIq8d9a%X1;H*ee$PL}V?<-DOkhpiW}k*^`nh0rT?m<y!@rXSS8$|Lk=LO3txN|<xpIwR_wk?TiKAKt@6(<n^f5&Ax"
        "oOh)b{-v2zOR5$Ut$W(~>((FVHlV$XiQ3QILMzUpNkwyfJoWGK7qfu31<{TGHXJaXnr~q2#Y*Z^HSk@BL$r+a35Klk-DKbV5"
        "8+I8L`j2HTES-tOoKSVS07sp=6v`Z@h`$n%ZA*<NWh}*KjUUs)hlurXAl^YTe&Mq~enzNJG9e9HSwSK>k`OcDAdu)SdKI!T<"
        "ugo9p0biKULm+jQJEki8o7+2+eFNisxBRSrCF+}?ZSD~=a*2kRpudI_rL!i|95=%_rH%}F^6aE16;hki9y#v`)q_>yN}U0!T"
        "#kP$q;<-bRb9yttw6rkFoGroat!pR#2~3WIWL-8~FZz^&UFYE<SzS#liC_oXJcITJZ>#3{f3PsN?WO7sCOKhJoS4hh}Nm-d~"
        "gaN)aY0j2{_`#Z(5%K*NQd65hG9fqr+4PS1m(xp@3!jvxH!5Sx2VT)TN0PoEsaV@y`8<9ELK+xWr%`hVl_^!OE0l{Txd7eDF"
        "w`m*CZ0+x=5)AN76SUca0Ng*Q2P$jZT5i&OaEXaftxVnbv&;N}D84E9iO?NC!Zu;}3_~XjN=6qF<ec7RyFyg%TYV0awT&cUh"
        "D7?<Uj@QSsfso!64=uG`VFMv5SaouL=~we}V%fp*tc+I`(3TcvqO#N$2omlYo=j^da}Vof8{hoS*Ri$R#BkD;!lFf6jn+Co|"
        "NK5~-M%bQaHl72Nqvc;1rCqTaP7t$qUJw79^&q2pNpU*h=BLreitX59;V(>jLRtyqN0<94iYx`Z0tQ0bGGa=oT>~u9enqjU&"
        "kN)(NC2d{sQo6rknxljk?%RaZ*qz=7hI99rZ+ETrU^!=FJ-tPuJ=65c_j98#P?Md>QvXe+)NtVZ<@^_b-URi)#Ak&!3`ED&t"
        "f#nCVnt%UVFI5b~Fa#!=K3_D9%mwQ$rPAxmTB?ir49d8|=IpWi|?XW`lX2e`Pug>QfG0mj2F+LJyCtqP{J&te>4J`a}$v0RU"
        "nrC3wV92cSMp+EJp)oe-1&Kdc6<%;YFMC`|d5uA|=%6lfGF&eFP{EL74-{QIVWBAPdtmug7bvb2fixMGG!05&q5&f9il6Z$Q"
        "t!QuE!f9`T%<uloH~!F%G>k@`d?PzicGdN!ft`&kF7GNc&&{2@C<qREL+qDoxLz<|6tYO702VioLJoyS6Plfc6UIn%<@J*_a"
        "{^N`#G3N-`P4<f+mjS~R=CWvY}VK0!5WPx693_o|3is?sNA>%j&D|oQxr$AWUR#Qm1+h?lvp@DW2PG`e0pW6oI!e92?vdABf"
        "7Tp!AZ#kV#c@>qq%Q>>s$EFx4(_sw{OVU^U<S6`1G?+Fqur{wcq{xK1KrvrF=~+HKtQW6U}jU+7@Nl&h8E-)0u>-l9WlWnbz"
        "96yf&&l$n9ao3NIk%=j7B7)$^xwj81#V(g}VxMXgxEPHP=Itu<_|HE{C$Ic{IMjBmgHHRx2RjYpsrw=)?@hr##9VwLd`jJfc"
        "mKng#OcZJiVYdASO5k3<=Pih=f*2_XxlyGGz!hOHjmkol7Mk8yZz;Pr|%6vhJMXnmWHXI@EY;D7xyEr*Mm9OE_$4-aH5@+ZV"
        "Il(;ASlKRcf#Ige!hwaH+Dxgk@iAgDgOL&6n1x}9vavIp<MGP_JU>2z7ccSf=}XjGo7lN<33}EPH5-jWb$S%(1}<N@1e-8;h"
        "WrJ}wlhd5xhD5bH}JEce}cImq0<}U#o-BN^AHQ#rYvaW%A(H0t($M7Uf;kczqpUH_7Ib?hl7`A$mlsN;*4;7+Q)qunLIovLa"
        "A6sW|>8)(m<y_M!wd-i?g;Aks10KWenu<<ZUrWGlM9I;5z~Kw)Vu@VcZ*|QEDKjl?%!3<cbmYrjHRI=p50nlxIgIAyux53Uk"
        "H7$uJ72K;Jh@JlUG{x|lHr4AZ3t)nb9QW<$ozG)twoRIk^U!1TsiQ}H_VP;44F2Bh1ng$(SBfdaW6Y<dt24=F=cEByzd!ROR"
        "cw_s%RO7$panHfO^*?_e>U5rK(bx-9BvI%h!6;D7qx>D^-?ic-xElUzA<XJ401Q7}&Ms6u3@(O~G&-1w_*M|3wH>bIxC*&Y5"
        "Zi2SFrqX*gmOQ5nOvh5MP#hwDMn;4slko&k?mfZvJMW=TD`FUqFrNpQ&!{REi+)t=6;Y$p4L@*~V){Ft(kejN9vI{!GK*lbg"
        "q@}MV}Zfg#h{m9KBYI4N_L=SLyDX5XA@y96tZ$XiOO-qEmgCUK*IA>&Kf9}h&*yMWMXHdfL0}gqHW>e&_%oBp;F3VJdW`A(1"
        "lUp`l!K~a^qCo$*NVr!lP;O0>0}@1DleP)57(9VZ<XHTc+nN{amVmr0C@QXj4MoR}Er{knzv-zt@p67ANPCw%3cF^G8~!oi7"
        "5(XB2A=8TBczHibJXRG;@X?=|uOS!2;nUd&yIHq!-Q`Gp`rHI}MzNbNJyf=aPSzi|JM@GTA4tmp8~wj#7UA?+C02tpLke7%*"
        "dj?v7+*~G_At1djh@obKn7YJvJhR%+s5X<uVHpY%G{*|NYNJf>+Ro>fg;qU$a@8Z4p-@(Dj3rw6bE?wD|#`)}YBx@MmJ-AoV"
        ")9>ZsF}AiYpxqhb<B#s5*Bgls;?yDEGm9#1l!jCE1`{dn^M#`9QAGDiZ6GN=%Qeij@b=AH*xT6_K@&lQPe1xdghADE8U5}M*"
        "RNg`+61j5Xr05RitEdK?g*mIhOCsQXJk>-h^1T}@4o%E*j&8*=9~EZqmOa(%4Ixz_yCK*6}9E>eeZjik4Jd+@FDCB*C8F{Tp"
        "k6>gt=UzTA;N|2{|_2ZiIPzfSPV#JzvDN?JeXNOJo;J_0bV|4s<=j#^xGw6lujCLOnsC#R!&6REWhc!-)c9%SDW)6SR9h>~8"
        "M~I#$b95KL#N<%?)l>zEEk!oehcgnRmWa~<8$2;;!V^>4ig`wbT_dwnqxFXT)(lK>B&c$hG1GD|@s{ZoO1;~A_hO|#id7`S+"
        ";jM+SaaqDIc(Q<}|Py4V<9ha|Fgk;>zTX^ew3%#>3V$f40!f$<WK|;K%^9nqw6vF`Pg(AWXEd(;~IU6Q_h=g8NgqDp`p(J^F"
        "j7uTJNhflIn#30*(Nc;(33N^<hj(RjB3YQK3T{F)=M;w>a$Z*C&vYcg72gkBWX%lrHaGF|=vcb#Gwleq=7w;P<^hSgkyPI4L"
        "ne#yD!i4RBBzI^5`k20max{?P^eB2Vltj%I+)_-m0Q@}xrn*H#Qpm(U}hZgMq?;&5c<MX<0i4$T9?9v<CjvdAen{a!rcG-t`"
        "tOfzV^PLET8=1BPlR*<pL~sDaZ-u7lcav*&HVahd4WUp+>rVNC-*WrudL?T<J1iM*;P+DaRb0$QWWFC<cj>(uKyMWZ;>00o7"
        "^+)mjC1jzyF*m82w@{3@RF3~zQ8Q<Nf0tV|-K;d$r_f!@yNl>Zhj3mivX4-!r3HAYq7iu03pyDY@SSBqog6_Gm~V+y}$MFu9"
        "C$`K`H1SE6v_NX*BP~6yqWfyV#?Ho2Yw<V5fdvrzki5BPNh6X>FBlM=y4JQesjuKg%`n@3r>|Pufmo8paxs+BJmHL)MP7y(3"
        "p<k<S;(NdKJ(LPXeDc|+xUh2#bJxYj#s;S2Um)@|*hX0j%a}1DhkabRa1nW{Cge{lKWp#S@cF&Zpcj4o>Hqgfu&}`Ie&;*li"
        "B@i|p>uc)njTo1Dfesou}<PHCD*N{j8&r`5EPAL18&;9pZF(HF(P3cUG@e<oMy1|c^RPwNsL^nC<O)I7{@0(k;2)d6a6a6YI"
        "A2>EJb)d8B{KXxJyEMEcZQy6wbsKGOMmrby|SVu_>L)DKrpsCbsd0kamT9pJ-U}-`u&}XM)>_KqpXq5~5<Jff+}*s}Tn8Pi~"
        "lOkkV0%<4n{uuW53x$%v7nl!f9P(rbvnpCb%|<MGvDWtn5Qiaz-}9_OtV*ckos|NMVq|D9_vzg|b2%;fiz8>B5LBFJK41Tf<"
        "aI^D4pp0r`%JxIi5Hca3QN7%b{4SKx9kAD1AWcr~O!7k*m%vdtU<>WbUSTgoZEa1Z4I*e?H03j;1JgW7=DvC*=HRUo5UkkYR"
        "r~}=M@&4D>5l#d2`yoF3_!+w03AQ%h!;*0}T7ph@23_-EQ2oT>&sgH)ryq$LuM#xT@AhSEovx*6QIw)gsVL$%9Vu5Y{XSmDR"
        "}I6;7wr7l^E~pTkTSa8b1bK##L}Oaa!}6~gy%=9QW$=TH`?n5@1a!0At-K0b6bVb5!GUY{OWfQ9TV}HLVRCGw|@0tGK31OPs"
        "{6HcDbN{OpR2(>`>=L{TluZBEAP_2jaPy&C}XP!^PbleEoy3O7h0t`*&sie&gaDu{(MC>;>Mq{SEQTBXNE-oQa(bCoq!<0Tx"
        "G+Bc$;%Y}9Kl9G|ptcz6ms%ciV_S-|r^WQb`Fq|HQFGF652n_>YEKEEqGZvqGu3~>+Oy3QKm`qeAKpDO1IFu11@h@t8wPEfR"
        "M@jW!Ok<e<6o;{bnpnT<uqy@AOkMN(neO%t&!iBXpc)MHjbGiQZjt=0D$AZjpNuy$v`znDNUNhkzyPWEb&@^lmTQw9(X<?ib"
        "{WR&FDZE)<6v^e<2Fk4p+(m$nGemFFM>c1nRINbMV~jipqxlR4%fQ;^7MfezLL*_)PdSrCdpH%YIsHLPIihqX@)nV`f)rkrQ"
        "W-nBEQ*C3LOsB<7bEO#l`!rraUAQQ?%0Lvs78~tr-MUUG^s=puC1K^dGi>?@rffJG@2#)6iPhMo3~rgLJyPv1mQx%%Yzw~aR"
        "K{#CU&<<cyc(xFLVw2<tCz|7f6B-F}t8_Rv@~FP;u5014Fu^Yf*&QqbXX9IOK?u@j$AR;nyZfAc^eciE$xkN5{>HV<RbCR=g"
        "u#Fmh$YV`fSDz(S%VWKpSC@$~6aS@1YgDwOM3#<VQRi`<^B>Xh3nqe|NNsEvXAkJG~=F=5=@-@(TA8fv8m%DE~GW_QjbEQ$$"
        "q=68~?tWnWKen}SfN?z1*T!;fNkuIIZiX;v&24#_8=s053x>>8EY~@6yvEN#Ulh5Jg@C>bb10BCB>I}ZOo$YOGZ?tgtr$0gW"
        "WFqPGBn(@YAx5gq=S;g(o<oj<6nUC<11x4$Fg4F1qd3adl0sW5MVNGUW-ehAsf8+1#j2oG9QCqOqO6&S10Ao~Ju;q#ibNJ<g"
        "k~KUK>>1w!m1cEW#dh|;j|D-xjtN!DY)RdAvs?7PRx6xS!<~%q5vXYL|BjsQ7Tulx4nmQV;y#}B3?Y~{P><&KvC(Y84A*$2Q"
        "!==Js0~664jaPVCV%j8#z=;8^WKvbLVYQz0ht!Aa*ar#~=SfHqwjx*RWpO5?APKrigcLe-%%jKNF;nvwj}m{myr!fFp{@*Z="
        "0tTQWktcJVSa+rZhh54}*uCy#%EjSE+y#Q~lio#4IOZ{W%2cadQi6a|?3j-U}7Z&UDbVSiUpzN2v;^F-zI$p%C8h?_r~8eZF"
        "&Ij)MxPn8@CH9IC>a*2uS2v3AxFA8KLZH2ttC*+c`h+#CBAZ?y%Na*xU5d~wKDwTqaD9DwfL%M_$F`{Qh#OJ+`Pz<V)E>|^|"
        "q9jn%BBq>?D-!XPJ4nc%1s3lKi)jn|8sRVLO57uANvb0GeiOO>SXia}BXW3nD~QM7lH3bcVnkSI$4>4BZEzxG_$dzksc!CXf"
        "1EGK#4F8p@!)57@dv;4udse;10RN;U`Ew)xJ0iz6>mm6cBRN7qIio|B+D3&mrJ>)^ELyT9T>A1xf2iX-TW%vdH;R<#ee#L;q"
        ">SD{y+W~I5~QT5C8Jd;n(wU3=7?USCrMcT0zD>q<IX76G3LGwK8U2gwwVw0-|WKz>k0QTqX=uVrGj4)Rs0*2Qg+r2Ak_mOy>"
        "c7S2_GA+EO@4Y;7mYIf@H5Fhr&}=2o1<v`|Xd7M_RHJM6DJ_`Ij6SBj#gh1K~Z9a+9U@=LjDDY}^o1YQ+Q=kheqqi0e83TUN"
        "}t2BNoja*8LASMy8IT6pPl|6=fzv_Rsng61}KUa{+?>fgB`*nxdL!9%w`w|P-FZouLRGEG)zk+Dx!$<ePY&;`JP9@c=I`Wl*"
        "_~XsIp*Z7Ls(HM4aUeOzq`y3R^bEuPT-GQlA~TE}EaK(MV?pO_JBQh92tOp(kW&g8WwQzM#sAXG78E*~D9Qu<C}`nByQTf@E"
        "gbkB`t3Gaq(9gy3Xj)>MPEtmDNM1O;&aS>kI5+HsFHF(gXe$qum3yQ!=F5PB9o`HgCjh1T~zG6hy*6x0jAkA5wtP1+woj{_O"
        "qX3FdEAKL|Vg6t0lbh(|KD7{&IPYX^o=+Yxx|?HbcufJR)~mlVXs~=43v_+U_1&J1v;C9L9lz@xsG&=|iKEJ6DiKWnpAc+Gx"
        "q1$J`Ct#n3i`X7Vg*=_+8$w17FHG{LpSjM+4Da9G@BZS3st;?nou##85WthXvs=+l9JGLO*d(={N02LtX@nKsjz|M+;0C4DV"
        "xd7O3=0jG@ggWH#Luyg~Z63L*-IsNb~L8NP#x*CrA+@v!o<Tael&v4)@P_!?iHlEALrwhLxDPv4NDe?f2`^D&_Ai}~Ar8^Nh"
        "yJ1Vr0~b`PI=FZXr^MzMN)uyH@<)gU5TYk4CkjB*QV%;H0HO^GT3@KovHHGzX&=4O6usdH-CkRe7Y0Xj!6iRR3a7wR3k@F$M"
        "oZX=i2d^UffNqBdH6HuQxed0B>n>Zv%YwM%{^ZrPQs@g`4N3{+)(oGXvjC44&luVtT)$C&gal?cLZYHtT%9>wGK0iF>QB{TR"
        "_}}yU7UxM=1hnP2i5lVpR~=sxrPJoj}~}8EDPoh}mlVQ&2>5bySxq`D^J|fSX;y!4lPIK(oFfmLuHAB-C2+GS$KNz@J6GCn9"
        "7Vae8qm8$ZnnMLc0<l#4#QU1)IKxu^{r)ru4*;vl_}v8M=Fs-${ly2(IbKA;-oRzfLw6rZeusY?zKyNDdt*2^fYZK1HX2{T`"
        "YnJY@15g&5CW)n03CHfP?k}Sw2HX6Hd=2JKs7t7*O&Lg|2Vv*=1$-=f2bhD}R%FoW9M;Hw!xO3|*)G7^F8JY&JDTnSPBOX1A"
        "?=#D^iJLcX3R=nqYuF#4R;eOun#kKl%mNQ~u7aO__{Y%A9Ev3qu{%XJYvAzg1e<$1qV%CWngx1RGvSE|u#T}mLF@sO`AiTb7"
        "F~>u;(f_3S2&WqChVS82ovvLE_~iJl>46u*<d^p9$|szs1&*onapJ+L_0m_EY|zO9!8^qDmWMw<;}6VxhB_>Ke(7HLXWe;f#"
        "ax^4N*dSQ4(xP5}|d7#OF|X8)H6G1-6+{b{)K~d~K2e$WbKkQ!a}v&d6;e33zqi5p8EdCj3L9dnUPGODt%1nxS<BmC6asf-;"
        "4sqrS<ajLdZM^B5}5qLc#wOOdw!E=O8Oq#L%}x6=s!;otpl_~-w_zsB{geLOmQfl0*8X(m(&D??ouP=StjbOTNTykG-Z&7xL"
        "s;>Dv=6gz!X507#0iHnDS^h13A+h0Ss{}}(_-~BIA_|ys^GPVUbZ=u~DqFiH8JB_N9s&vpD31V5R=P>poj2wzfXlbJ1Pygf$"
        "^_Gc^y(a8Z1$I7z)Ba3Mop*O@I6UgZo6`y-D+<j-<GQIMv#_y<m?ELjDH=haN3G8Du+q=}rh-fq*{d<-D$MgA001BWNkl<Z>"
        "jeMwIFG=cFUr!7&#N%gNyzIY|MNdf3OsSA{_B0lRPpr%e=RNQzChcQCDNDi)&3^$|H~2#zIdJKzpf0*e&twY^sY)X3Yy+~^I"
        "Z{S(cF~<j30V}jE$y!6v{UCFJFKk&CuyOGCiu4cVV<j(r})h9?ROn_3!ZI5W9N~eD={HE?sY8cXwMRKBO$rE`szEQ9%35d!="
        "s{?OZHm3`$d!XsBRWSZ_4oPiGhphH`DWA62SV$xGeZ+QMWw5<%E(t{P6;;?AQXND`qX{a^pbzsH+zzKM;sHPqj$$eH-jkA5U"
        "0zus{NOwo0x6LHNC;iF{dF&#{#&nnqPRRD$y3?~De9UjZ*GcFb+4zX3OqMWfMUN6zqsGPJ27#_^L0kf7xXhm={5yq1qX1;@r"
        "ZNRFQWZXNBJQR!qVsjz9>JhyH=?7=!l&VtG(0O)%{k3()Z|D9AC8i=sMDZKX39Xjau5aNi^AuBuW84OYZ4WMMsE&)%<B9O|A"
        "|pn-JwUNiz~)X3FCVt$9xIh|=(Oj!x}Qg8>+2W(aHDDB=H&+V_6YkeFzj#v2cDb^(I0b>H86GpoSgZ{XAO~R_In{N)z`5evy"
        "dtXdLoM}k3|HX9c&beq%@&}FE=&z*)*Op8KA3>C3b4$w{XtSIXZ)fU7{USVG^0)MpZ0I70&UW{2o4s(jIB>xe%<PFIpQLqHN"
        "=WNnQ%$YTUUe#S6QA9+4D=EDqRQszQ#N0}&$<)#tN0CgUl_!<htNN1^g}nvEwI4SQ(RE4Y6B66#et9J{azwrt?!4zSx~aayo"
        "#)Cxs7qp^&oICgB6E66Y=XEcI49AKkXmC*Fzgs%0LC>O;+-gVJFIl-vk$M?VYTc}ows8uTn1AoPrNZ`>YX2lWXIU;9`)wM+T"
        "5Q<M?x#3CV=g+0Gi%Ir0ACw?n%4<o^rUHvRJSx{%4AW&kid0HL6ex=WO&7}o`EV6#BE_+#_+u)7SB)Lg?nx9VbdG0;^a>qI$"
        "Cs&RnT#!k+{%sEf@bH@+}=fVYad>$i7WGD!uzcvDpGyHYcI?V;bCPnCJI^J7X=iuC6w|N)Jk>K%T38j%j!Ad+HlvjjU1Lten"
        "@l_vIP|EJl5(>?C<Q0|J-CemX4IKZLQfvrBW5KN4-{q=X&CJ&zp>+O^z0+w)APC5rz_1b?@GN<gKg}sWeMWLLY%Yqw6o$$Qv"
        "=2lK+`#G2F<-!dSvfe6jF&et4)<Qu&<l$+%(>w&&kDLMDn!uH96!Pt_*GMTgH(wO*4Zf%GO-1hX1a;}|MfnK@UhSLN9{IX%U"
        "AHjx4;SfO+^lFz9iC1=FQi9L(&(@mcv+F1PFSS0B=LyAKpr_O9HBlf@vWFcmpi|D~rG@wEY1a+a}m-&<AZ8Hy&4TM6*=o!U="
        "ON?YQONl{Z(a#4vo3{}q9C_+!t*;}X6FZ9s{vZ}A{2nT|c+V4^5yJc5{^0B4xm5R~%0c8tr2rI$UmNhd4)lJ6+-QkSy^MF>c"
        "?VB>FOe8PE&+bW&ZEK&XgGy~C1#0%9TZV?LgXfMymR9sK74tKS|)@yAL8+Fj(_v7{w1a^;1movW{8OB#F7aLv5b#rGZ(HTUS"
        "v>it`u}j3xn=N_&`#SGWN`+c{ZPn1%~Yr#-v#|^y^C`Vn(!|V$Y$Jh%Ao3as3@U`1mt*!IacjUAJ=t^t2fHO~iU~7S9(|{Fv"
        "7zMLf?JdtdfDcyFZN|N6i4^J!D@`oFC{q0GY11skR5Sg&xY)y*OApVlO+#+BDyUaR=nt=_+k<5klm>y(V?Q>Nb+N=bPwtH1B"
        "m^LTqZul%f-gDbIjP+o&rqGV+-p1EiXhphIBL&nTWPK8Popn2qxYDjVxwr*aAPP-E<@#MuZqQplgYan09p}y8YzQ8QsB64;f"
        "XYD?Y4?5Uf-^R7;S8?ag9lUY-HZEM;gYS=V?doM{W`K9U@)f*w=MB^wHFdvp@5`tnl;R?qYEywvN{pV6hTw_fpN&(!%yqSlU"
        "bl<sWGdWE^6#!)yCF!@aL^Y&&R)MSP6{jrY52`GCC^DiyMx(if`|7X;ONDHh~)b1F4h}s!lkBwhkP}v_IXaJ@+TO;XHm|vTm"
        "l{KvkrQlo~&==$Lb3Wo9pZ1nU?4gmIl|77_-R1G@QV$<*<Hf3oZho1Pt5}hTcq?OHyz+$)|X**B|5g(FvX&9^e<Be~!__K{l"
        "Vqd^$%k_a%PJ(hNz9A>x<I+j5P`Tx0`J(H;%#t8ZRIdvPj-C?`l<XP+IrczAChS)gowB5#Sky*1=Zc~}Nb!3(IYm!-*Kq+_F"
        "=gCS&9&BTP34ilb)45og7=WQyOEWCVtN|mWBmf}66FX1^0F^>JK!{-?6Z(}1<!P^Htc>YW|;%l@^<j5puD52csl267URf&b6"
        "<eSJ2#FUf^I5|m#D_LoCA?HI)sVvti8efWU6IT=xGSw3yC;%7ev$Hdtv^%(T^%`pB63VqYKD~EO5COgtKBN>6q}^Y7u#zYGL"
        "D*S0h$?89jhQv&N&q-HBg<%kVQ+$B$;P+8@eS<kZDTa<VdBhi=k^uMmj(__+88=xDHmv_=g%DEcC)y$zmG?E?_qDPC6eLOmo"
        "G6J4Un@9XdD@O5vrvsj?Q{ARuzknxrdXNN1*VI2o1A3xfwb$B9w{*Dx~6-G@DCth6GhECOSixiHvZDuA`XEVLq8CJ_Zp7u}`"
        "29la?J+KgK8)N-&tkSja<TUL`M6))aM}7){FbL>DwhH~^)Za0y(FqUMUzqom);oRde&9Z9=pBADzjh>Ed5WARG_P{!1>pYQ_"
        "Y3yi}kqfjafwCsBvw<L&j44ltOusC;jYBG4;SX6SnCZ2LSH~*#L910ps9+jm=QCbF}Mz?E9ikWSg!CG|<aZ%+L`ir?(Pc#~J"
        "DIj@oP8s9j&qd|Lui-eE{0fGZdvkIasGeQOz59bd{|hwBRrI^3XjN3Eq~m(HbZHOI9^b{rMj45jAXm#_=`5f{x(HK-!!hPgB"
        "#O7JRr)0nM7r7V_4D2)$)D#`!pk!m85am5mBcDK##M%tR90#kKBvkLiPwv(uNSy7&SqEV(vjQpWYeL7bEDB%olhdoN(D!6F`"
        "lz!PWgf9d=3^G+`xlJM9*CcSB*jwpHfR&GH^p#AzsooifcEmG8Br-!e5Z56<>(Yw@In|(wEc-GYsVWOVtu`Wh#RWZ0&BzeKQ"
        "`7giOmqky3nKe=g!;p!;{6Sf<6m>rU_K=Rf=}fBA}I#P?;GCf2uiQMMa!bt0b;?3@N8O0erjnD%EFE$BfQV%G2BQgs)HPaoq"
        ">K1SF+l044a^&CF>$<Hu4p2EDdj+{KdwEqb(>-AtJB!*KY5sF}E5oN_XK%+0@G=?*CVKRnkM$~MMT**SNR6ut;LmX#dCq%oI"
        "87l2hcuo0?W)cnMYyn5l4&?obKO-BomBI7*Bjs}aCX^^0Yo1p~o-dw6wfJigD0vO5f9LBszh0at?(_T8|I#B>L#opG*B|G<P"
        "p;{z@Jtc5^xt1EJb%;sP7ir+sf!q&o!LzGN#6L=*&G}B(ytb^tMftSFgefM&qyV?cI7&>ijBYg(;rH4bL-A!tgSVr;bAP0oz"
        "3Ik=a1leQ(U`o4g32SF)A>Y4!D2+J`N6EV8*B}t_@*;o!w3R!9V&3a?f&dz~+!m7?C$-T3W7BQ<F-hFBY(c6~GBqC|+Bqo{x"
        "fV;L^p5vhVh~eYAUhbUS^tPuh4H9pduE3nJD!>vp8jBXE*t%W{-=VVjCXo)-tp%u;|2qWkm76yx3ynOaqvWn@?psJ)KD1V3<"
        "OBE<Wu+ZhP;Aw$2Hr4H8(#q*CfgPV{u+(8igsI_XSZC7EH){!e`krXxLvsH=0BAGr}>KM2R9j4(fDLDgo4ku#fYzNPeBN%6G"
        "dG;=E@1jy|;^O`$h6l$u?R2oc)<CnhArmMfmyKElb2CEy<_?^uhL=YZRO&X`r`+4JI5?QXFfA0zIoX$L+d6LDXuz3jIPQ#b<"
        "8lKpj>lMEr$8c<2Hq$Zc=PaNP-(f8cmi)hzorak(>~t1wS{tpUQ-4>{>2a{M~-l#c=pDVF&;ei(JMEwzIO$!mj{TQA@s}=Cc"
        "9l0Jcwj-VA01;I9Y}W*!gh5(W&8L2rd^5a-R(Pa7a#DE|(QGAU8rHXv$+ob##1)iIS0b!;8<Nj2r!f2M@5dyN||3MTmgm%LB"
        "|^71hFuHGRlLNhCZgO7+tmG`ewf@lZdP7d*=cOIJk3-HlCr<<6U^x2pK?qYm`M!_H<M501MSj=E@fPGR%4M@tmy4YcYt8Pjq"
        "WfBX6kY|;Jv><lJ3CZ>sSI!F7YgNas<QQ~AYl+SZcNwA|<DdDWs#{SNxY=&~4SP)Z5$O1%BdIaL7<XhtHxMA?&)?-CFG!2aV"
        "jub>J&N%xf8m7ptDt?D!V8tpWuTK%Ng%c*`owPhqLByl!SQIqm4Y2QK;mmU=i#|P;R;U>Nl+9M&hmy3X4*jW{`m6CJg&lm&H"
        "dT?D$gh*(Oo;dFl$Z+|`UxngWbwsKogEU9SZ?+#G*~>6Cz6mqNu?Wqr=3T!P?Yz}*TaXIMzRtkHC9Hp^u6Qwx?HF7lbxb3)("
        "|fb4p3`01ku~v+?4MnZ$V>b5EjViZHy;F;X5!Yi%AOIlQXQh>bQURF3JT1-+ccq1i={J{_Z!?@0}u(*U;FlqZkyh$S<Y9Iy>"
        "p2dp5-Oh0B<YeDSQ~J<P?8D;pP^sl)M@N_HSx#y>?_nX{#Ur&S4gXp)E^#p*(?JI952%aQ`0g)@I9n;VbZ!ER6Zh%AozIto<"
        "5X0pg<HF=-pT!wLgV8M8)xsY~=Sdzp)pU=e4%w%37F&QQXL;=_}NaBmwQ)EOP#s+}bT|CPK+2cK;P#6{LUJ{|k*`$O0OZzfv"
        ">GpdlmW#+03o^2x@v|s)6K1&1RE!j#$5o8d>(1_fn<FJ~r#vXtV0^)=O7GuPn8NYw-9P&QzVh8~Vvz;jxV{hV@u%p|dcwio^"
        "FpjmT#Tr;tCq2T;Wl#KKJNec2SS|AuU)`5-v1p8Py2As9%Dl<V?W<iO{Njz#j~G63u)bAKwtU@iWW}%48k1kFxipE;x9%{Uy"
        "@;SYGc@O;0<TEbYT}$FT&_#B)mU4Ps|h~A`m6`$KUy{VRS?M=<`2S1=k8TOTFV>C(Zv&4&gMi5qQnsAssuWsQLNA=XEZa6lU"
        "k#`-x7awk2uuM~bYc#h$!=`drEA`isF~ij2MDl(A9eo{`pV{61;aR1{Y_u9lzo8i(v}Qk3!M$ZL`pL3EnWt3sYWdh`NY)!Ra"
        "ne?8Mu(r1Kn!g7wUF+#aiMvyb%k-t50@elsdKNJg`AOGY>`1G^Sgm;=OLJWsJ*&DYucX0pyJ^AevmO0KGm1;rOh8rx{E>iv9"
        "N3~K1H0DT8adhw)FP}e>5oe*;glXCc7&0Hw^<aUrU4&V%5p%NP%<<^qLm}lC^J+{-hktTGT^hzmzPt~$Rx|F6`*uMgi!2d%6"
        "Ut;oL*Ax~eHOFH1UZB0CK<FEEfL!-vvfyT2roHf*r?R#s;46PgnLZ?uS^yNo94l^@rh*3Kjm6h1fnd3NCq-B8?}oYD6f?fE<"
        ";SbiMSGU`yHtxc%Q1V+ycQuiT0Mdh2mNrS$B>?)q^tu4o*(7y|yWq9nPFSkeuMr$Xroxm}(&DE+%>MIVAfP{P_4IoDM={3I@"
        ")4q;TjM4(AfyZrd~pHgV;Ojcb=}3{MxB&JtYQwsCw)-hKh&5h))_WZwFR*Z+_n8HR15I|L5T0!&=G^}1p(`qi)Q;?C_BF74O"
        "RJ)6Lp%w;^G$%ru#ST9H%M8zy_=@rD|ks>LI)LQyH=>%AOv6*G3o^bQ05gq-ssPYi-j8P&CcqU(r5T+%>IPoBo1$dz{@A$Jt"
        "@kD+~B1W{uY8}nBbsQWYi^Dm`ZreM1s5h85*OAC1B4J$6Q=XHkUqouDA~rZqRST2K*&xzDl?zSe-u=eAxN`Hd1fP>&%uwtC#"
        "R434F8JQE;yBJ?Xc>m6b3+L{{NPXi6ONyCF*tpW(4EO<dGW%Y6i}v>#oERe4m*9U3#pvs_Zi~A#s2O#zWu>Bu)nt}5f7H7kT"
        "-G+XzZyrI^uCU%7v03R(vlULz19x5dvQ2Z*uHv<?^yQQ{F2{cTudeAQusw#D%|%5Hk!_Tf&PYOz39MaU+SAQHXgI;)qDiY=%"
        "OSBhW|;{1|m*mvWNO!0Q<iMKv?93OU&2qNrRsTBVYcNDen|$M+-*o`m?A@G%STdL0XzvHHHaQF{!OW`UkDVQ3t^=G16`M0HW"
        "xW&{mmLqLKv4G*bwAz_t1X%aL~w2}~W))wb<em_yO5xv)<2(?N@vJhvhLTES|N#VjS{f#%@lo2~&bMh)!@Tg*LEaPhuRF6+i"
        "@bK|N9G@IXZk_8+aOuJhZrr#k!Q16pNl;cZm&L%DV&u$l|JhS?$0Ia$ws7g@HN5}9chP8ViLiz0(eZ37g_lo{pC}P;o2yr@2"
        "uj63_u+t<qEiLuue|kgSvpyV%5an;ufP)v76~KQIGQ%mYHf%jXgr?c^t2=Vx}Dt%^1kLAV@9DoZ@jit%yJ!NmrNTK!uouEY2"
        "D$?_`28_FybsDzGfahpoml@OW~KvSe1oC$kC@S#iNj=sV3xeW$MV4Y?SI1l-4R3O!~O~#&sBW7X4vg_-`aD^O>Yo2DzksKSb"
        "wfn#nM8qPYwerpE-)#&k^e*Zrwb^;hNvD>pY9agvn&%N(Qgg$WV5R|pNcm>f;b#yEZY4Bg`wXf?`cWpWsddO``vQ(?^r8pFi"
        ">M-S2No?&le8-t_gU<eKh4YUtOcy{-ZghHR49^&Zn6P!JIjt|~?AI{4*@~(qi;G+2d)Ae3WlBd_1-;>^ZQ{HrSbywS&o*9gR"
        "nE^;(8M};FiYrD)H@eidKEqt<bLdLEP>3rMBnXg#;SwYVZZNKGb$9v7O7DH9;&<N6MspNf5ffcgCMz@l@Be+zdCp@L(^PTIi"
        "+O=@cG^hz{qoHNhIB>eQnEi&AAdK`RBQQ+iGCW4x6Rz!6_)UOg9>Q$tg4^=pMRxht!89@+wVM%@~}k2TwU@1N2LCHAB<IL@>"
        "pw(xw!@yD?_0$O6C+2IL)xRcAHcDQd(%}>D2LXXxeQbHua+$_i@cYQ7xljF|uZ(V<O<5v(NaIuYY`<LT{O{3pCL9ZBRRWOcn"
        "TjoLt=6WIv_ZF$M6#)6AMw^9XZjyqRklqV<QrvRzE-&2?g}=IRXGYcaL)Tso_DwYOGKcQ{a~(R($rY<0<5CcR>;Xe6X=-yz5"
        "O?Oi>t9xD_HsnKX^V{1$Q@~{7DNE451`{<AmaG#Q?j6&hKYL$li{gLfos55tVcWv)~=e_sMSQW<t?1^fPmY%<OY3A7|HMv($"
        "PR<kwrtEAS4|-NX!KK0;2_ChhzIjxtmd%3d<owcrfkJWBs1l6sy7-CqI;z*Ic0T2E1-E`?2+`b>!Wy#aREc;({a#P$R9d}$S"
        "A&r=jmFuZy@JBWV*5PUw?HGAC`7*IbfRzol-O(0YK+`izukUY@oYrbZ(q~Bx9%yop4G%R(MV&9K~hlq<hTE(U;U<}^UJzo(Y"
        "X?dq#{9#+DAG$0ZhSTw5v~le<A#B5s4C)=k@e-bo|0HuCps?1)>36w#vo>i{_G=Mf}DQ3q?|T)*I^c&Y8wjpIWt%*)Gj}Bc<"
        "YuBLik!e)C2~JL_>>o%O7!PNgFn_GUW2oapMRq5crj*i^pV?;U*1C)HX{oxw!4Mn^B6R~7P0-~MPvM@J1ChryY-b!$!E`sS`"
        "8iKtbUEcSTJqxZkDu4iAA^<HdE<5tJ2;(!N5WJI0LQ1L{@63v0_$e-i}<G`c3986~lMq{>cAQE$bMTyqI`hu9A$<)G084uCf"
        "!%w5CCT#@&s);|S(`wDQJRBymWXh^_8;uP{y1KktWQDmfVl%!2g7Uz+@K|BOMoZNjj`%g2_AQd4r=GkquipCT8_Mn!)%A{58"
        "MN(2t95!hKEKj=sjf<;r_y;<gJ#=uCX0!<QrK`5(z>xx(B1u_((#bSgk?`AW&?mbl{XYsG?g|ev|cZ3Izq+OQ#?x8X+Wc4Pq"
        "|!5;V|PxVw!v|2C3J#$DzYOn#?}OVn(6Lem@?;F`5|c3u(SwYg*AVVuVCT84PIRm%425^PvXOnFhg`pj&xDLEFejbE)1N=&I"
        "Y%Jb@q6P@A`I=+X11Ha0@V2MUwTr8Eh86)R?R)osfgk0_W;syP{01k!o6!mXj!u&=Rira&U9t6o!~LP}??s@lGZnv8skDUJM"
        "6qu;TDE)WV>p^?pI%vcp3%wRGy4pV>Jx8jaD3$`J6&T;5N_Fo!0GIlh?gLQ_0BjC67P_9<&ed7PQ@$t-}lc!jLlR*KHOh7zk"
        "y@hS0OVDmMlT`zIgJ4Mi@Q?p!o<`4KzSNUvPc-w4bbfK9JNFLkzjC8y&z0eAqd(Ha=P&f)tfa<ZqF?^@QyrIUTHW5$glt5gS"
        "AEY+g`G9c{4))B--dm~kff*58n(Jhg`&pUqCjJ#rLi#%mYjFlxIZ+$AkU5SmtqzPHTM%g3!;gFCLD<9^ypmYXC>uwMJ3{C`E"
        "l(ZJEafJjg5b}M*=v7LsrENAJtV{&01fLYFD8^!i;a5oq>QZec`aqF?)n7<_(xKklZ;UO^D+P!KEDZ)#$j?irt&L+C8|Y?!2"
        "qdpM0iZJgB{!*DW|XkxH2Qlah`DhRqs3LNA=fXhd^VniSTtsN%VdQiYsGpl5@gf(ekkfr5#kqUo3_t%mX|X-jkf9p$l%tBQ|"
        "VpUpC5V^I>QK+h=*EbM&h3IUoM^RNP~M6`esmPvxwqi8&$>`Gq6^%cv~%@e)SZCEn^y4d#kHH@W9yb+XNdn+3%A05dzn<`b@"
        "R5Y8{dFe!B&&14*QGjzTXdWAbp>Ey2t!AgL8{he3{r<D3+Rtw4{+sXU`PqrN`>$m-H2%9!HGf&xL3pfQ*rT!s+nA1qcu9`n="
        "c25n8D<nPS778*|7A(@cF!7G3L8XMG%BFkOWT^Ix^jsKe%%&h`C&z?*C&5CY7NDRH<DV!NcNZ`lf??{h1KYi30$#GQOgj{6*"
        "iW#G64WUh~%<T%|?asji0eQ95dG}Gq$DK1l4Ec#C}e3Wv_MNXGZe?N^2mEnTlee;*47<#t>gIrV9jU_?+D?Dqr>-yefM%^az"
        "@8te=7!ht0}iGMbvHGX(<Yo+V3+M%r4>>aDe~y)6`Eer$()e)Y#Q9bGlFl8jo>T5AooQApeSHW-dge1l@0f~;f4els;@bN%+"
        "{k#60(t=o6*>PJ8NJ1cazukGsE_3LJAjd~KlNc_YO50A_jlgcBPTUD<=QN7hwIGWTO58gA6vA_M%KdRTCs@aD771C#)J(ABC"
        "*5kvM3I=2H&;6F*QE${Nu-qT^>$H5PjcZ$q<<m+QvYLm2nqmqa3aHWP8P7YGOq$x+JHv{?5$c(^Oy_WlX{JVo_+jzFz6F56w"
        "MUp^991YyfC|>I4~#eJ48(yA9UTN(0#qf0ac0M1;wZ1tR{&@xv%ZRJ8KrWlEJ2-W#?y^Ne7d?i(<i_Bm2t51dB1Mm*s=n3HX"
        "-Odrr&@1g+_yrzIu42s}eqgGZj~o@&%X-z?}t<7;5|OhP+9yB5Mha<8zH-9`(Xgop!D?@XZz3-&5@Eu$uF>c@`E6aZA~tX})"
        "tirt5oACE`KFBP01|9@RS&J$ljC(}xuuoi>b5KcC~FDV499^4<K82OskZYKyhCgwhFakf15Xyo#tjn5j3Kt6rTb9AUvtESu@"
        "{tgA}7XOL|)8PQ<iRV^6N)jXnAUr0WzFhGLfX3@#OS%Sz*VE|#+6oZW7ymo<ygP~QxIOGE*v%_0}Q#fe6Gz?$q<c*LXVjetI"
        "qu1AEt)q*pnrd~&NutwtCV&ver)D&39gTH_j<c{ls6i2unT#FE{a#z04rXnB6<2eLrsL|*`zma$X&&^d#|WwGy7fxAs`K+JU"
        "7lCeYz!5G$21%%83<@IpV4+9qutfKR<kKRxO+?aWJ0}e*Z4rdo~d+J@l+NcPD3JEt%h2)nnuH!@|lD(>7<7JuDZRB8Gc%j?Z"
        "U5z_a_;P+rh!1#i8uR0>J(tiY}Ui?vaCa&>v_F=W9GtXE-qVexu)0z0*`}(9$3{)imT)D8i^HrT$>5c_64-f2i|XQ{F^e;Y>"
        "#V`rF^BxV~yP0&2sz?%y*@2ZaNgM*^yKI~sZ@`edFi1ipUx<dF(1E2f&`xsVgt#+5k{Q+3c$XEs);(-wOQ{5Z@M*{sGR)){D"
        "EWFZ!CL~hF=1w9ROK!?oXAGB+EU0;nI79?=S92{~KW4(UQZg@jkP<h5;E{`(cx_jO)I#E7nEmDkuF7;8?4o9Xcdi?l_&d$!w"
        "XqDH8dNmdgS<r7jpHr*Tvhnzf;}hFFA3k}iCx<U|`0~WeXvY*PiIg(MRfF99k+4eDioSgEl^#8Qs!S@QYg@Yt`$HDFgaD;<d"
        "TBxf_+vc(PPgNts{CFn&J$s55;${hyVK0eX5iKU;uX5Iq!ndStAS9WX=4Ql^E^f*;#Ge{<Vn{M>_jr9Xgsdz1j~w%Mgw@79("
        "CJ8OUr=A#OSltbG)=Ms2n1hg>?x?na|HX$UQ$+GM(0l4VyC2JF{rC;e4pVMo|ym6;r)s001BWNkl<ZeV}wUtA~#t>Du*c`rW"
        "6$vxbHDadmA&rE<we2DN(4iqK3xuO#w&kQJ}j$g+>0Jk<8?rWNbCLRQ&)&N}3c%~f@1f~*4%+5Klp2Qw*XLFRK)TG>d<Xs^y"
        "So&C&gL>OUdu4b#{#wuRoP6!f?D3#4<ZDUpIn;Yh&o{gs!Vf0HzD0`cvYq##H+wN(zu%^vyUWd<~TJ~i$omD86vB)yecF++1"
        "Fb1bk7fcA#=_=;&Dw{1D2lnaX$J*XnQ|0Wr!lRK^J#n>;O8VYjL9=09>6L9|*7hv|XK0aB0r^=26kana6Nu>U)(v@TL$xl;u"
        "f}UsEz7a*>!=`~^S)51Ep0HC2-<SI=*EN|Ti1@&yOb1K*p*pou*d&lJZUls8_zil6}Kl7d4~|n-G9&uK(wHx@NJKa3|m|in+"
        "bsYalb-yv7(cI?SI^}ctt7m8oF-J!M?_0x@$~w$?`GrbaeBPMSwl=V~gBa_J+}5WZbP#kl3q<T^|l_-WyQbjY3Rstx%A8?5x"
        "BS69lT+AL`_)skKzh5c5`lqVq~!>-n@&iKrE0wPs6+Sj3Va*jG>54GqFxJ$>>_`}_O4DwS-?V^&a{pNjx>RO7*5#L%3L^=<h"
        ">5fh@ddl)6tnEKV}^!51{4|RTdWuG6NoU7I9*_r$1gSSm-IY;T-gWiG-QAoSHTZW8rCPm^=)tWU^WkOd$9LMwtMW*o%eSU>`"
        "4`w41F(H6znF<k6N6_{k_9T0sEZ0_sX0s=7ouC3hS)fL+xTp{*F|L?)*9h>0vAr8NbIq7eIK4d}*-SIfM6G^9y+Ox{@@O(<`"
        "OM?_Smj#Tl3tRjxTVe9zyCnzXBU>R!=7HPHubyT)fL6vpgYsJH#IIM0B5&9)yjHEci!ArW+kb3A*nz-pjyAFk$)y{)NcZTJ8"
        "yhfnY#s5^_5~FkJ>GG;4!tE10~}D-Mk*tN;Yh<WlYw4gSi^5nO>arbaB=&u6{i2Y*)aCxqp2Jf3p8EpKzfv$%uks$l)IOLO!"
        "b$Q4(On#)2oP6ytVe@vY`S6}sWMN8w0F#bQ`bFQ4ji+R?S`J;ga;C&O2K7Y-4U*dhDEQDS_CA_1tDFi|)`1hT?enNCM$IteP"
        "|Ix%h*es*l*4-RD@*G9LmXUFFj)6{BrY-0l{;6QMyFUMEmF^IU}W}+LgZp$7gV0n#<NDWpUPgE=vbnpH>ZSHKF%lK8Lre>$5"
        "VILk#U)54sy;e`t-bkH#N1b|GX^in0RfL0D!GJX!Qi=d-^DXl#pUrDyZPSX9a;0XmN+5<51*vS#MsKZp!}u}#d)KtSwrU3fg"
        "%65Jl!Pez*gR27vcEWv7SG#tf?OZEVIxm3M!URF;+nXgmL-V!pQ%H5Zy?meFY#H|O-cj2g<pUAnQ?|DaOxs4Jv%?s%pcI<%N"
        "P3Ko8PuW9_xm!t!-UZYZ`cn8>;K&>5;t-I9!n5dCd_#=q66tluV`+h(yfoJyR@dg4vWmq@A68^?F<zLRyo`ra>KcwNl(tI21"
        "D%bIcc)Bwtr_x#z$1E?RE-OCFmGLGQg15b!&|=d1-rw@bHsejcO@Q$>Df`TZrIh2KLpL_x>s>W4r4p+V`8;VG`!94h52i{7|"
        "%=bo*-?adt<XR>)RDlM+KYl(OwpD$>AZC$B!#zy@dEQe1Ib#{DeO49Fq@Ez@}@2FMp*gcm_W>hE?ti$GzW}L}L57>S@8Y&V9"
        "X|=FodlXzV^D(n?&UKJb1`;GBq*7{OsnYKmQbl95zO`XoO#-vw7n%KxeDZ_b4e6L$COn|i8-Yv?u)%=C1-ZX#{5?=glbK^oY"
        "-tz>F?_bZC@?s5X&Ugr;(ogG<~^lzX;m9lRVrnBO^k<s@{^w{ol06ka`Wba6#<Oe@m9*^3X9@^1PDUvr*=KK4sdB=k)Yms>w"
        "*2P!MLyO-EDpI+aG9WXIsw>pQ%{LSpi-y)oed0m)e3h843qgC>AW>+Xk47t&Cgb#%Ie9MqB3Q&q$5+G8&rlma#HP86bN9@as"
        "=>{oWh$wXPJIj1&z<RJu4*WZG9^+}F{QC+ZH`3=NgY<P}L3EN+hL#oBT2vExFqHi?jFmrfL$bo9pk`#Nv+wUdgg_1PCnR9o_"
        "$U+S%`RkgcST{ik!TRG6q%5~KTEnRg>MzvsM4=Oe44Rm|sx^DRM`u)#-X>^0vIb2KA)TLF;k~g(1z?Mkal56$)?>aa91%ZoG"
        "6A_p3e4QfJEaYr-x`=-wfSVXS<6ZGp_{;A5jA9*!m*UjLaPhZ6$QfZR-S#=OQRH!e<K=`n#aV`VjmAQu?PxA;ED6%Ja9DB!T"
        "+2da<OM?Jv2%x?b%-HxV6L#V@g_*uU}%o&6myd)>OT;78vD7SrrC&J-`q}G8QL0*6$|=Y`b2M_vr<FX@+o;d6D!boO&f)bJ!"
        "Z9u4bNDSV89S8Z2Ntwg#N={{F(mWpZrFp%OkVc+1<IOv(qy@e|Bi+ByTNrfO@TNNin&?s%71tpI_K|g3`hJi0YBA;o}8jMG6"
        "J`1|pGLw{EH3YFqAa#1k}yIJv|W1<h(zwQ|MI-_rS|@euvkSk1i(c>@YVhVKqFA7UyUQz{x(r`^<@+jn(wacR$uf{bg3i8$A"
        "az1j_YISbsHfS$znpcmP`7L2&`4&$3zNTMNVW+qMTU?geQk*fvF?#Vk>v)i*;C0ocVozEH)-oUyl8r6*(H?+3CAzvVDK+0DS"
        "A1fM5T8a*yY_-Ov0{)ninY3|udySE%-l?wdC-u#5e?zx!?HhUuvWi&Z@Wr7i-YLu{V~-wu`vYB0A8Y1i^c*$YqEEjl$?qBJ+"
        "aK&`*c+-^>AC5FFQiI!rlX67<rD+FWHYW9BXSKC8Lv>^{-0d`m`_^Gz8*h3Rl7Yj{)>}HJI+>6UftYJsazTA#c4<TyJ>B1<y"
        "0vTRIOAM_D=Ob{O6nc##^geU5)5RpFY(_a$B)}*E-vJyJ>}#kp&@TQ;-p!JRF$S1pELv2Vpp5#t$==zk_$-p%}!B7Z<!S*JY"
        "uQ7>wt7^76vMJ>h#(FdB*2E~ewCaS)rjX3_OA<_iX#5hgchyVo;b3i4YJGu-Pb_UP0}kuO!QY+Pl0^5I17T3bGd`@V?g!<o|"
        "2xZ)VY6>_?>zo#soP=2r0GHJWXSj?SP%QpIr^$n#`u9IlgnihJ!w!UfRs6;#gV{dJ5sZc1Y*X~%cfZUkHORS8&mW6XSRf&0n"
        "VL8EjYKE|XnAb14Ado^CM^TIc&o2q$J|xb;pdKE*P!A*9KvaozRxge&)ZvEjBkq_fm`LdiG$;@-ROs20XIfodw*t!-32C6QT"
        "A*EcmmxvM9wMGpB9gG18SYWQ7gQEr5TVl)_OY0{<B5&eI-QYDPw-<QXmv~JRNkVABH@JjU9q7oV^Q43>zv2we2rkaNCM!!!b"
        "6TjoqsvBSvx3IDN3C;8J(pIF$O6@u5D^hHid-{f$uFv2ungSkIm2j{`bGP!pwEaY%X4v%OyQ{^MT&|#(U<=vqJXf74bxI74V"
        "}=X3UuO`rf|QR@XG0dQ>Y{b$oQHTBT+I*%L^sQ(U?C)bCAHx+Gc*Q{#kfDCJsB-A+%bOv;KYLyLz)Q=ewyDT^Ay;(|iUa54|"
        "dIrw94B$SHBbb5MfLX38&ZJd_1?F~b!J(G#u50Mb&yF_`wRjb>YG}B<vW0C|WBP&dtnJa2kMh+DEM2~RKIX^r`Zx)=**Moi~"
        "(n;eql`3_02Q3>}Ku9jG6t%vwuD|`!-&to~EUwt~A+8J+A)Wb~Z@#JB-Cf<-zoA?%Z=PvfbI?kzDb3Z+?xz0jUw>(~AY|a>@"
        ";T$<ef8)o-M@cFj~+czG!iko!w2ubuQ?{vlcCCG_9SN!VjcN{Qv^N2eK;N!?;)He_%e7PasBz*NyG=yh|W)r)owP7oAa#?K2"
        "&^VTjAoCI+rI33|b1J1RIUj9ucBUaC%&Y^(~FOKD8SSLk%cuDPZ|~@R)9FZz?prQph`y#~V~}`?`FizOG&z>(0G5wRQ7`RyV"
        "d4U0K)P{q9iNR89}S_)<Ij*Oe{ibk(SsScY-wy9W=n7Ru}QKmI3`FE0O`dXm4lT=%bARq!5vokYJhY+WK`?%;HI#gdE0TSpO"
        "QBVU_HP}~xsXON~V;0(#KG*%an<%KIjVdgyRD5hv28Ku6;$Th^<smIMKWik3RejM^Jt{nxaS-voKb{r!{`4|X;s+kIOQFPh8"
        "Ytcs@Ti<5IwD^7V!?U8!`IE5@;8K!oLLfBAJVhwQKc0>6-P_e0DbiB#>l`T_0YvbthT(X*uKT;|n#_i3b;)Q<DjN^$i>EIwI"
        "*F7F-ic0kWEMkxZ%BXr(_iTJ?REX&kG^lunF14G4kDyfnlZc2MuQZRoTW?^h(01W)-0SBf(V=bU_Y@)Oj%w(#;kl!Q#tIB<l"
        "qWfvX4pcsF$loPvSa~Vv~$S6b(hK5KBhlN=M@MeI`Q1Ojg?)YjzLZy?0;dXJ__z9cN6|<eJwV>)MA+P0(Fe)cdR*rap#Tx;5"
        "f7CW~v$zY7Z*2g<nn5}_HBFhganx`Xl*Hq;*u8WRd?4pga}wG{f5T3ug#`PhU+7K0|Q4xc@@iPTl4Y0Ix$M-?Weiqh&vUU}#"
        "^)3FJQaBDa}ztqd4Q&q}c)f;vF*?;+8)eKyy)+?*mBNEO5N2lj~z4=C7zG=^*%g(NPDwSt?e0Zgcaz_DT{w5d_d$hF~SEqx~"
        "HBAER(<9&hAK&`e%vw<e&HZY%aLnym_Fg_0()M~zt@gljmbye;&0Pp`t<}_c642UuQs4V%Tbblc?P_1sG2EVj+M%!#<B0lKS"
        "GFM|0)XJmc*8=52@l4sa}1v&u4D{l)y%w4Y%FQ<IxuluVdl68&h4AbyzXG6dV6T{(HVZ(#;@_am?TU{Z4(U}aT3%f5k(=Awh"
        "S(k?QsF7Qz1+nZV9M2=+dZ%i+S4)FUCr2I^)sQIB~rAVWTV0Xr{o_t4XJ?2vI1tns!!K_4e&sn)kbgmhG&sX$n!1jfO;fLQH"
        "W6wvpJ#-h8@af@2%4jukH4XtAg>P31kNK*LeF*Xfzb9-ThKbq)wdpYHj)&JuXuxpXZJp&V+#=!lV&5h%@H$?+zvD`#29V(MG"
        "h;Zrn`QFk~~cRW|U*H@3bCLGaKt*%TiuYdWsU#nW}>)PIy;>nb1?WPV-o~hMqDV=lUByIpU!(q3tX04%kh**t)Qkk4(O4bKM"
        ")%$&wT5Z*vJ$?DvW6fuN%ago&=S_J%VfDIjNGPbC%-L>gBkzOKI#NGt1bCV6Q7}<}EsL<_LBj@xx^Nliv@EvRC@937`EI~aC"
        "<y)hKFAm78ovW#W=h0ZOrL%BnH6vpd}knF<FTPUAAaXUegAuZtYUt}3VVw8qoX5>1%sRpqPVxar}y4@UxmVoT8*~(=@9EQ9W"
        "s_g(LB`Q({sxgyf`n}I`7h5HJUcEi^bwrXfV=eCyR$87FE(^-9Vo2^{g1<T2nMx2MO67RbMEiL^5HotJ!H<69h4LZEM{X@RO"
        "NaJDz}{2{Z<9XxOwsk@#6uTjLoqTzKI1jT;2)fM@|r6h?V&9OcN-4u^Ga{dgz&;RMFR%H%WF$@+sn9iJTOlTSXgg5>_ad;0w"
        "IFHI$Od2wZ-!xa1=WGw^=L&o}TQ<4#{hBqOclt?(J7tfz4zmn1Q8+)p^YKFe?J^a`94{liG7q6q;ZfbjH+pc+^tk2O<g_VN3"
        "P#WA`>QJEN_-$dV)@pQZbW56unOAe5&}cBe>S5~aG2ut8R##U+{XakdmFD4y?p)haVAwYwr%u1GN`ti)RKM5N>B*r|xuWI6I"
        "{xRx-iKwH#Yb=5)?UI{@?2guboA`8&QFdMj%Vb{tm`)qU+U3GNe^F~tKI9Ue0gPYH1+3adhp<VomDFud1hLT<n=-EKtKII{x"
        "4mep4x%)?+`9KDBWmiiI6S*1eX>;OQh^|(*LsATUtz05SjIkA&eAbjC>ayJonC8AqKb5<Y`niR)o0-HD^WP$nch%YHDJ)mJQ"
        "7Yb)tc!aN^<E2lyHMEJ2nQ1b?bS3K$9u+Y7BYbVV23E~CPjK)|7QTw?ZE6L|5vm=2o&VX1z^T)=N?W7c#qg1Xg(-ctx<S27k"
        "Kw4I2_Hyap|Kb}k7$z1)>Sm))MZmwl5Ua!$}zH#|vM3=R;%Q~fbnfug*B0<rUTT^RTvqp{);rG7#J^l4x|4`|4Mz`<YHE|A{"
        "EGy8$5hYR?yFU}Dl%?8WXJn4~i&!aABS6LZc>oBmGag=09V+FriLyGCx@DWPx8S7-dKHa?t%<>-aM0<QXv|CKb||WNAfi#HZ"
        "<L};GOp{pn|l1!7uGmc%T=31fgpkUz$XOUSZD*>zjh6leu9qPKtPhwEKITQ+!xrxOqCB3Vk2i)#JPfeF$KV{#mgkGuj&HefO"
        "3(^WGzGUi?6=YC!hSr>_<oqx^wHE27`&7AHLM{XB9)|0LZ(;q0)KjyMOWxUEAB#%cJKy!(_MLHI(oC?A(eb3Sayw|MXA)CuM"
        "I(^yvJlMk8l&;y^u!`5o<S#x?BDb#~d;%hR4J)wycTzIvmf#V@TSu_5s&n+vI0A1RmhDVOvs75B>b{r~0e$M#78KGWQcP*Ic"
        "s@23-CrISGg!*Icn(PP3oP_u*L11YCp2R9<x-;0|!S-mw@volr17uHd`B5xp}Sa&AhbYjI3Ff)afsYT#6jm8T5NrR6o8iFr0"
        "vhj&^EsMNEZb%LU3J{M!pdiJ{gy@E<&P!Fb`cre8=4OD*4P;6eV7DTRD;ja|^J}tf7AFU>6+eljDcA;WHdmiP<fh0A1{4d&Y"
        "@QBL0W^Mw9DOhrVoTp}Di6p8qlVGI3bNhR6}2l@nhgdjq*LlPnyOq~DMxHlk~o#N#X9la;6_a5c$b`;f`x7YLr@5-yk<5Q{*"
        "A|CwkY9(5f9X8)K#xHZ2VbVU2z;LoY0qz{emCiUM^fLH$tK)wWuY~B`a>{7K^mDzo&Y;tMiMJ1#tU<AyZj4I(;<<15?<bYNI"
        "&4x+*D|0Bs1VP+ZYxUw*Dyr>a`Jp~Bj#@g2BpAim=1Mt)<^2fiB6+QznKa0{?$pi2%%E#B(J-fi95zo&zn_q4jQWk?+zW;h%"
        "(;`ys+6gp>Cy+!3fz;@9t9MG1ZxaiD4z|2iLm3kFs&IjMOOv(ihV`)@NZY7%lg%{U`&neJ&42mv_GJf`_KmDnVnx8*^ZeIru"
        "UoEccKmEyn(yfC#c6~yDuw?{3d-lSRCc5l<ckV08_%<AKetdJEve|-G3Tui+5}J+X+TXolq3z%P_IHhV`o{gYwYt8cmDM#@a"
        "Ql4r{OK5j*j~Wzfve#o!>(cLp6H}_lK88zA&7P_O~&Tpzgk?ef*f>=W(8GjjyMvybb+w?y|JoQc$f`GXlCOhc$X|xO*I@3jL"
        "<%q4AmV?<&P|kZk;8pjqz;6#QQu&^~k~Mv*;shzKFT%(^=M>a+9t*8dWgl;>&nHK{0OLys49uQ@wccLf5bFJK;sIZ%SB3Z6J"
        "mmMEpG0DW6O0>C;CF1id;tKeGZ0B<s<$N6P2$T*{bDiFM!exfOmCwmi3TrL4=#x`F{WOtE5MQC7Zkxt-6oySu4uhD|<g|FI!"
        "+fKv!C*1`L&-{}}n@ACZIWcCyp>6I-V+`Fs#*-QC7W841*1Y4t!oldm5me>7v-ZixBs&r}h<IRHu{g*%efnxKXo<BcStv58Q"
        "nenirWN}le^*w#{?1hewUK&~mFK#wmdI6$98(QXGE|FGz9#Cc))~7%DCsS2^-NNB@CFOD)`Kr(|-!eva3x(p>3}cs%#TLVLW"
        "4aN9|6?jdI6wH}p@ejNFRP*!MUJb!upxCDmhqw>!uu(P7>aWUlP1wqyE8Jinic-$W=aibuHcK`aSBZSj>V1foZYa?6=#drVX"
        "wuSxrMQ~DeM<$obmS%61d1OJNV6pgAo}4JRo*bAn513HIWG%{K9HVH||{5B;?meAAMiL%R{G1AB-(NkOTazT+{w~-tM_lt*_"
        "o-q74L1m990Cyl=Hu-zX!6J9pKbdGzA!xxVw^hlaNQ-+%R2wzoSz=0ufh-K=3O>d50UQBpjUwdW1b(m*5gA|ee3lV|8Sfki@"
        "#qq*=OA2e~XV8n>#p!8fA&VCHYIWs8MIEO(Sxes8J17vV-U<l3Hr{UYbwx#3amsUg))7I@VVPXs!P$1;EbzE|;srg}Im<#fZ"
        "#T8srCLjy)pPkEGBi5Zg%b7Kd%XMkdP>ac#TayT!$R_m}<pt1!$pljh_FJyOv!@qk=FPr)c6MpV;^EVh*+f;!QaC2X6JFi8b"
        "zL_OuB%$B>iOZh*>J$&e)O<nD$GnOVo`hVz589g_eXE&W%F~ryqp*?lu5)io6_WA9v)S{O^U}%KmWxuoga17YE><5gV*L6b@"
        "cw*D~hFEGg5C2^o@7cb#OhV?ahdM|J(om(Z_s35`3>4P(BB*DXvHg1t0MT9ewK?8#=fa*49=+wfamA_%HHkdo8B7@8-<lv~t"
        "z6+{-6NZJpMD(gOPY_(ZwlmiEXCGxJq<ld{QjfKikXV2Z)N>t>AZ>E`@)__|Gjn-)|IbxD6T)#=%Vj?d0jYxgzrke}(QXS-<"
        "^Q5XhsPcc5_AcPw*aSEa_7iVs6`UEaV<BVtLW&ldj#(B>|ZZ|vDbpWYzF(G%(7$f<^3e0`-j%F4ukqCwL)}32ckcE971*S8F"
        "{T{_bA?qwa08z*>+HEwOiX{@t7mAjV_4&hx8qQD&0Zjw(_LPjH3dz0d?67U1Tj55cyFWWUH~s+cMJAgygIAODFNob7arR!@A"
        ">?G(_-wJEEZx!#ZDKPE1yyP_jLS!da&dX3_026+8g-TH4PBCI9}e1~{^I$eDVDfqjIWaElzOACuHD$NE<IN$*v$Z<XK16Lih"
        "hfqVkg_XaoY&Z(QHApU|8wZ4Q=n<)SGwS(OO|c^I1THKI4awjn16CkUL1ZZp)$z-UTB&EC%=**N&T$_vdwvn0c;2*j_k?E)N"
        "lYZkb003dYyrkWr9Pc(D;O=Hz|j@mYUlq<-?rCsxog0{+1dexSeji@(sfzWFU1$Fh0B`C{BbNA=~Gk1Rw!m(A<o=7I6E7*UT"
        "9D|myZ;6(LE7GmkFq;xW?cp|NjKKx^)GI^ylIYWZ;D{H#{#+#1I((l>kh`JRN85ANJPdYRhuO&bEu>tv`a2{9>AP-Zek_n3x"
        "W86`x*VXCv%whsTK|G$+WH2#rHVQHXFbH8N4rmfU25{0J!s+x8IPXZ*Yg<`u?QEK>J{-($AG2BF$;e8bS@=1lN@xXq4sjg<H"
        "eO@=efVdfyNp?H-M*v4!{>%V-@SX!5KWivFn;B&#I<3+U=QZrESIlTt5r?l5DxpzbIGg*h6Bs;+}hdF>S|Fhk6-G}{kw*GT$"
        "C<!ae1L~wQPt5s%rKdn!?3|(gtAc6|UWNhM%axY4B_hfkQUHe0XSk1xXll#_o-#;^Da6=h)D2h<x_dBfa_IcU8MOQ^Y&fN;;"
        "`Bf%n`W-k^r<ibk!fvMXCUJ-@Jh;XnV$NAi@OSO)6j%eFdW$AOyqf+|h?`qigj+McvjKC<p9(wF>7J{sk+s?Sf<JHAr$_`;t"
        "5@<4n2V~K#h&LJ~u$AT5VEYe;t<d#L;>yO95zx)rtg2SCLAq^!bvGH7&=!PK)E=k+*&me1|e&n3T`T@TI#A5-4V?l+Y)NV6{"
        "B7QRq2BD%D1FdC@j>StN5?df-4n3zyu?eYBITl(@+YfO`@jK!;Xc<lEV*KS0_(c@cf)eNQC+03SB1En%>whE$CB?ObwsyCa&"
        "Zm@IO(>JgDpD({+-f@yHB5V_bDfmyy1rhpX7;j<I((|#)vV5|Sl3{9?Xx&6Y-2{rgnsq#*LwRKZ(H==Z+`cw(R!}myk!V$sZ"
        "vq3foN!K{#Q=PNipkJ4SE5eL$nV<y&0Rm1Bf&0ks=7yI>G>iO8hsS%&b62r!uy_83lqIQ{+*ATA>{Xm_-HG6AA?H8t0iq+k7"
        "_WJh;9m&vb12B1;D`6Z;2N7BrHM)VesI;kCjXG|`L$T}-3_PuR*U3SsBW#?Mf&a^Jmfdt$?BvoTqCyUhWH;?@jX92+rEUfdt"
        "z%0L$h1&y!!@XMxNJnhRnZz14SE*(>|HC7~UcfDm_R;pEf^$_umw6(pVYOSpnR%Xy)y~Klgwe{xP`nMNfm|8xO2$`z4)fuRe"
        "38~YW>Bm2Ns-vU2);4mQc>KD3qo}+0^V-}@X=g2_&6T);UHpyWN=$1jF+F@()pRh{bU2gm!GGNQm`_mX4JUYq%v8ukjidAJ_"
        "g8goJ#H@Q_3A*~#!wfPzT&Z{-Z;o=Z!2sh!)jw>3aqC`0}Uo#?Ouyp{?yDDQi;G%e^OZjN5_zUWqFOjsF_4U>10fk{=hCYN)"
        "|3O2d-H?gn;<_=H8pmWEF_Sba{EDFCRTtxl)%mKqh9u7C(!C-(`Hlg5v+VnYvgvh-ezTxFU9VvJXs0Zeu0>hJ{HiP6Fi}erQ"
        "G-4VqtxSuX}d7Kgy*n~KEcCz7N;Q5;@dud8pp`>v(S*GiX)1bya`&qx#x9lV2_8@5wDvhW*qCqe+OZ4D-7F~C@ct{1BZDtw9"
        "_zQ%&&xhy#zHWCCz@AY+je5}pQO@r{A_lqM>;%DnBG{(#wV%Mi%001BWNkl<ZO@a3qvrHyVV!Uur$Npn9pD9z!+wcAQH@`Px"
        "VXe_nB9qq2N<mMa99noc*XQjw?kShcST}rhd~EOQ#?HE4o*XHjNLhivjl%l|C(7>$nG3XM?$@=O2MQ-LCKPBOg-(DtfGD;U5"
        "2vgUgWzjMg%(`x3@0I$qkiReVBX5>bPc<cQ?cPwSb?}0>aySrf`oB>m!1AnHMShjEWiKq<x6`^3Mk%7zE6P$A_ZRv?ikr?Cn"
        "qO%NRe&%;fEh8m&>VEZ733o+E|iJuylE4q2<5(&2RP1Z+%B^zVW6S^_IcqYpd&8U*E8C_4(<gMRbh@V{LEjYS0_ms1hDVESW"
        "K7B5vQS>udJAkZ?EFR?Ua3bbfBRn7qfN2}Dx~4KTIswKSX!Og_!wG55fYnww%5<SAFk>*VazHXYJ3P~O7zJ3qOwbO<ZNKn47"
        "s#bbEo3kS@R8tW2&$fJpOu0T}UzqRMADq;~E2e77y10h0;;xL`hDOb!}7k^o~G}-|883b8=$JDLFb=iB}(Eg2m8_RH?@P2b0"
        "U%ouDpJNp0crcKY*{8fVLS}7DXJc)wuc}nKu;0PL#`5_lBRzidSm{j4_8ImQnixp_AeeOWtP@6t#vxl&Dof4~9}C>fMxG>vg"
        "d<@)2rR@NLuHz=ctYNZE9!>O7orheo?jZu4$tQN^jvRz@S!$Vi>keRYL699v8LQQM)ZW3Ad!sekG}J^a^9X!AAP1~v!lL3+P"
        "VL(*7t7fN1r}6tDSf_YUtv!Nug13gm~Au8h2;WfV@76d>sv27Ff%lT`DSB_e(L$vRHfl<Li&H<dQ8dGb||tt``;&6Q{)EgDh"
        "DWTePH|ppJ850F<k9557$!jc1^+Ger{tt#21~{l>1Y?QiS$y_-6?b5r}bu4`j!O{q*m{vg6LtX*WnA%~7R5;#0!ianZf*0dp"
        "E7TL#W-RlgNd9Dl}8H>SVG8+!Jqi{Gg2DJRx*%-Xe;&%9aG@GcfmeI|-2TJGDs(0(^jXRdeaECp3)VDn7pwA<C`sY^-U0==H"
        "2=B6u=hjSHD`}Mw(ak3Ip0$U-<{pJsSMht&Rkf;Wv#wUJtJTd-3)yaVdJ16a6ptH6s>Phm>ovO`C=E<_Qb`x|%?EyoP%v=YU"
        "z%_;4WiLmqRWhV&C+9rs<3Bf%vf1qAw&~pygO4rhE2F)s2oVwcw!37SS)IY?49e^luag$7Qy?7jT2Yi9}L;+<^6U0G<*BPYm"
        "_sLWDl|+O;zcNG|sOnQHZGWeGAl;d!Dn+=u4a_i%E~uW;plHx!2BSKo=T<ey3++{F9>-c_uQD;Pkk!ci+kD=JgwT@7;HF=hh"
        "v)@x~2xhCMw$Y^h!!Dw}m`+O@R}-MV?(O2k|`YKFJfa!=16*0k}?b$xMis7`&Zs2{U?5{4$4jeR;j@2FHAs@`z>3w~sYn8(g"
        "bxV-6@N1-qR5h;;iZ0XZ%<khpohH(?yB(A*kKi>P8Pw-?RQx9@kCK^<u+fyb*=y1>~@$<8x^$b<>MDi$~@hKklSe1Esg=u40"
        "r<Xm|YdwX=sJ^D^4##?adZyi5Z)u;AAm*p-j?J+dQHCM+FO(N%$httrxEORXrWRzeMk1!r#L4~S^jwu{!_<11<CW`8yXh&!D"
        "B`%u@HXMYRF%kOF-xUTLs^K-df~r=ZGy8-7->EpD;CDFJY;0yQEy~j2kya;uUQCK2$0d4iN=+MAlPimk1}$1TN4hY2*JG&#Q"
        "hfcf}ak>Lc7zkaZ5H|Fb*B0L@M}TG_LbX!?~>wx@P*hcWu{sAO-M;;q`M9xDl+2!tvVcLTzU16hhPI$gP9c^|QglAEKb9i>L"
        "DpN5l3Wz?-2H<ZwaZV!_Y&@62a*gWkS<pnv}5f78i%(^NWM-&EJOHcf5Af)99SnhXYZ!-G_Tbijdm<H1`xIXTy_KKZqdk51H"
        "S^|ZadV>S*X>s-HiAYUMA#O9F#3a4}OprDjbQ6jBI5U3qji~<HzM3;p*QU_I_jkGw3qqfl`u;K`Z>@c7cd>t|1V|f_-p@@a>"
        "`-f;2K6rdKsEv&c8z<A@fyD4ZA;9>Og6uE<@-K}T&Vlv4?|o0-{qA?|@CPl!v&`AG0KW(H!yo>w6+CNe>w5Q{cdZG43x&dxF"
        "$&iWzcZAUxMwHgDceBu#=lGJ(W57-HJT>HMqLOWgJXgYHyMu^N9XwY3+o(9mzRb-;l;+W(VGlZ?=;L)?BMQ!zVqQXb^ndK+S"
        "%GR=pVBDFaFy<t5g}t8}KNV$yyUd^+jjd>U2$%;e*%W_n6uUv~BL2S&{-|{I}nKU<c&QI|tVEWQzqGe?ur{4aJj5-G1Y)>Zp"
        "c09gRIR<J(Y(fJ~Ug9X@9wp%9(CjoUqjn$ZwmU6qZn&sY+h55yTu{vfJG)*ROX4w;!q<0nT}?sRIV#iqV&Hmu;vuM|wpN`Z("
        "lhQokE>y>#e{fgz6I^VuTDsBzkWvQ>#6_*{$8e`wE+)YE*$9A7k96ANx#B%Ov*y2&b?EQ*HVm6+oIO(+7`j>zGMEBqMK;3#p"
        "nJ88PUR{)G>P@g48Ob;6E8*!YK5Xmi>`+&oq1q_aV{v`<>_lHYIW+Wufgm3=RdzU91Il6K5aQ)naryajy?@>5{_6-BYnl6pg"
        "WC*-%|d6PI9((b@bUWNzixp6SC5Jo{;Tb`jHC=fajID8CVXH!W1Lp3a!|yM1|ryGs=fjtXK8ci-ZkBO<EF0N+|j)^?<gGeYv"
        "=lwYR!s5(SYKqsCM>uO;uM|1(A=~_>B7lFFN))OCJe`%$_ElNxKYGRKFnWM7t5AhmRr!EMI3Y;I&)mDmEU@mkvt{ij-6?rK?"
        ")a5VJtUtIeGaz4h(`J%08`o4Xr2zdBcVCVc}W7+aGtu-;tF!Ne#vH#b*p-CVS2C@0!k%j?1rvWbE|pV|ZG91z*uQqM0%F{}="
        "Ulr0n#OQ-Gm;pJzPkxJD>XzbnW{jPKHnk~mN_mLupW(`D{!iOUjK>+){6*R`}qru0CfX2;ZfCsN1e@9DaL2*pthu^C{KuI)e"
        "1upk>Je{y>1yXzO-YsQgQ6=yb9gP-3y|Io@&lFFm4S*P#>VINrIL!>_mLXs!Isz&3n{&Pi;JjGUxY4MYQ;~WAn&x-e%bbTi1"
        "`QBMnWfAyAu`S&#ec}qF<kj6Mge}{F$0EBuP|oaSY6lco3{+X#cpTr3o4zbk(U`~Q}@khUW<~1$2{nb)$5K`FAr?(+<Neqo*"
        "$oBQUOs+Grw2kkw@oeUA;W2X>D^$%~nrm=OslFaU=GZD+2|B9>wFtQo;3=a`~v;E7j6O7qz~ksesD0j(qR_&v!oN6I-}cqcf"
        "l4;kho#T{UZ<R9>}u6Fq<4HyD}qb9DuOXDUx1sH@6cXBT}Xl2KKgUA=tS(#xZ&SsXO$J*g#aO*~51>xK&OhMFN@IHGtAlUQz"
        "cHWlaW{AzPC`M$@x;Y2EJhsV*$nL3?;Emp=l$Vu_sF{&nk=4Q(0v7*enj!4kBqmzlV3E;6Qy0F$@(_svR$s=f1$mdlyl~f^@"
        "b7Q&j*rfg(1dtsWC5ADI1okDNJruUwOd@k)F&Ezi6bTQ);%0gs<IHgtd9VC*ieA5sv_^Ii%+%`jl`gKCu_DMov(+@-3k4&ap"
        "3ULuT#X~<csUeS_+^1KaHBjud}gpR&ksT&><q>=pqTAe-3}SXo>r{+TxKX80|*^?ob^^y>1^7Hhx3bb9o)U6z5PwCtYmEgAM"
        "9T@al-!Ymfm~&ZLJrJ+TPmKojbR*y1uUCqhr-;O}nOB+q;IkTwaz;NjM(Pl}_g^6U-Zk7`MVhGzT~_n}RQ**<hk!ccgZ!V_r"
        "Itw<&g<*NvOAb1=HlTBnk93OFa;0%2LICn4N(DD&QNm_x4r`@jEtefsIAh9<f~7WB<I?{nxI+Obe-F2^)WA;2$w@e3Uu9@=B"
        "^wfpz)YiDQ2e$Jfm#b)RVi)y7}2Lk-Fy}dmv@<3xj8!6T(BKTQ0DXw2M8dC}rT94NX5dJ@%%_)&g+h%LmEe7Ipq0^Him9NVB"
        "w}1I(J%9RCl`C>%`^K|r_8J;$q;w&r&FdT5+}qaX&bs31m^nh@jBOmr{!kB}JkekX62|D!@h+<Mmde$tqKTOK%#G(GGgBp%0"
        "?t@&wO|~<W_POXy;WViaZN?gx<<|N>o6Zimd-{_*g3L#9t$&AiZZ%vkTc#J3v|XGj|ecc8gz#@>N60>Wj7DM#l}m1zZK`^Sr"
        "m3LO76Nlf-*(fbUd@b^G>^MkH;t<ngU`S9*;(dwT^O=?uO!*$QeesIGFdlPC;s;DQHT5qS_oEio)E^JnP^c3gxUZoQ;FoCoF"
        "7d%uRuYkHZ}?kR5=|`|9+vqR85g-n+e}N%dUMFDsTX5}5mK4Ba1f6qwD_?v8YP)z<3mcl7y-lD#goO0|%77xBj5ST-EX=dv6"
        "%E|IO}I$m<X%p}=3n19H9T<){4l-Y~#zh1EY_dfnzamKYrm1(cp5#o8xP*ZqAL8;B!LsNA}eOm+U%cK+xCmrIA6^;>`CT;Ab"
        "^zHAyZ`{I8w{8X4lssFKM1*oKq*|+HWPX&opxQXN=dxKFkJ0#+YZWV=8m*ooY22H(-WR@RG$ZiP;5Cx|fH)3e3I#|o5|%#_l"
        "rIvr(RVBr)6_RrI2O|0!QP@MjB9{MYTUPG7NJVg7t&qEpwp4@;{d%7MqQRF#v#Ka?}C_~`CMBoIh|LUMybKzv^}tSn38+fHB"
        "E#Rjz{fGV+z7v2O8!$SQO%J1k3&4gh~OkAPPa(z(a8%xHEeTBj+=wbU8F8o-key=b_sJX_gS%nUVDJe6jZ-qDVY$=L_CrtT{"
        "`G!H9Y`(dqf6X5Oj3^R4$4!lDGxO08zLKUEqcc-3Byx}$*^02`GER1^dZ6w6REH%2CsiTq#Vjp1EqpbCvB2&m%>FV`dmK7WJ"
        "#6oiuk+loup8rKm~-gsb~G0rZaIur1Lf-=%Yc}pR>P~%#`NXR(m)$OiMk6Y^Y#>z6Gn0YP908tNy_MG8dhnrj1mCDBCOHGtn"
        "$*5ALPHNjkAejj&7@8@Oh$>&mDiE0K#%{(aS<$dhwX2SP@((ZUck;!!Mni-PUX_}CHJUTaZ}zQ!`})Ux((B9>kA$_p7Q*XOg"
        "=|#CT-++^!xwFR`J`m|T=E8VdDT{}*47Y2qsvCp*O#BaR4A5KCL7nFJ+OnGD)P_Y`@Y^q27Gqx>;*VzP)V7bmRJPG;cx|+^D"
        "43bcd{oV8ApgpfqT{;7}p6&E7!Eu?ASu-Vsp@M8-fRUkk7|cCsSrz$BdlL3DBIX+EkUcpK>5jiH{Tu2DFkdXf>ZVb6Cb?6iJ"
        "|G{0;bYqe0IKw;0^FL`)kSYuemc*U9Oz3qoBWbMZvNJeI<-n4w{&IPv2Oj${`XeToW?ItUdaaa~lahImve19KUMjE%1e+$}@"
        "}&c_GhDSRP!L-HCp6d0AEE(KMjV~n!d*}@)~+c8B59R>#?kT)A8zq2&t3xuOOyS&s@4Ut4i@4WxMKL6?~yJ6SKa%_=Z%0{xP"
        "SR|}Is=s*5x++kyVs2IKW>@)qQ7gqY8>LpuHB$*9JKo<vP(Ht|P$+KZuee1|2#D>D)o=C8g}&eI*&%F;e$n~6O^4zoXow2`a"
        "Xnc>AbtECHz)<WZCtIESv&AAT|bByMI6=%6i5_nKmYm9ZTwg&mF)i+Lqg6sp5hqZMZ%CVt~+ayf(#NrU%z+no)u&iT1)7Exj"
        "B@|S9<dJu{L)$jSF<+=Dy=ECMY0rK?jAJ*lV;dk;7}D95tyrsD#1%0qg!i>L@mI*^Cv|Eiyf3a~&VOwEM@z2C=Y4^RY6kX(b"
        "8?ZS8Mq>-whR*|_{hmS^1$4DLrP0!QoYtYp>{qp4RTkf9OJF{L)n*`AsDlfLS`rjogoArYBEMpMsNTh}(VcVkQ0Le_X-5c64"
        "=AXLUzNhXXBge}KlGSTYBh9PGZW8BCX%~Je0uO}Cc<3?cchXRJCb3gD{sZ{!v`6s9z*MY*wt$8+Nhm3JZP-L=^b5H?yFkXSj"
        "Nb^BKMgxPXuQf#=(?bM9eiHz}wIQ;M`<wfSq8pxNv6xq#!v$0wG{@GgBYB(353^C*J3yix_sF7lu##GsQ9H^7k#O$!K)$g#c"
        "(A{&VXLAS=T%qG$!AFcv-!w`8jLBY(VT|fh>ng<T%oftZ(TakFAvvOMVIjt{t$QcdNIbje!Up`dO`NO*Vxy;w|vakKVC=TmL"
        "Ke)M%Jbnb77@Mu3vJ8oG1i;r}@GW-><8B&9VeDxu{|ZuePqOXm>BK?Q0v7XR5Q(nH4-FEW9{*X^l3BED=qQo<1?-;FAj`B{j"
        "Q_aJX{Cf+fgAlW`Mw;1Py_IK(!K*)q!(=pl3CLoz}ip&AClCmkdjQZO2lf<AdeeuZLTh2q41VSFCd+UA;Ns(OMx)!TLDiv>f"
        "J(wU4hftYS!D}?t}f1;yGUB{KS)`|sfW~0`aRQqGITw2MdbXmdQkAQ2Ri2x|bLR(v^&D{vvDd-1=kh9;~USW0~JRPqUAtq#)"
        "d!0wv!h?-N5grx=ilI-Ori;mdQC}APS@uilK<u5P1)rERi8G2qkpFnEIb$f!Kn?BdjC?~F&yE#}MRaR_Pf_9nTd317mB^&b?"
        "3QU(y^9snz-*|@N6h21!ifD1Me#x^Y3H+fjd^)-&g6IQ;hba4?8Fo<0~^C*kEM2)lAK0m21*PM4gTQLG}bA-xp&zI*e7hyB?"
        "p(tz0ug3NecC7BCgH7Yero_g$}C7Q>&F*s$A4H=(w~9l09a9^5mpPUp!QCcU>Lt$iN+%OGc&r{#1kBOv4_kczn;gmNYQv4pb"
        "_&EvcbYBJNK%ouJM+ehGgYlys)*#ZbkZU;fI)K-*hE)tg;)+g{CcxX{iN3VHSDaY^iTrSe$a!9*9ABSl&hJAjk1lsXNsIprc"
        "V4~F8_5jNUQ#ZpmCDs$b8Wwh36>*DEGHddh!gA;>voEw$}?Fz9)UKvG)X<C^ZTWF<?GTB(N`Mg50q@F!L(b36;hNGzp`K*h3"
        "@k|tGLAs=mnkycNnk%@a{c_Q`$?$U-4s=;5D;4W2jrSOSSiQPIt}D5e3R!q$I5NW{Lx3<-I+d^v%EmI2kybaiRLta*jmM2+m"
        "C7Xb(|`JzQt5>GeZ`|;rRW6c<_SioTR?71@i&r!#si7D!0X;nr<dnOPPO1uLwu^5Ok&DpQfjv6Hew~M02>gBIV9Z*J5nke9e"
        "HPrfborD1Pm_#v@jkHD9HiY@3;=%xNzk5g%t?}tVo=PLOO5M%md0B3+u_zv7SDAZimUr%9{PH;drJ8ckU@12<!OtRQ>5xfpE"
        "llR>v=n^}##eQa9RHKC^1X_D+AKt?M@w^M_Sj-BgcagP`+7QnUU<6Hma#nBzX^%}^60<P_PVkhvU#7A=udZb-uB;eIR$-4rz"
        "rHFKnWKBoxdu()>Z+P~}GDW3Rw4jT^jgM$Mr(&((QQ26a{e{0`oY)Ozf>x@E<Q74ER2pb<1Z4VwiuyH8|w<~h73ZSzmhYXWc"
        "+1QKS3&j`(9}e$~(?JQAUS||{Y=}-lh<Pm%__1wt#=Z0QG-=~AHZsT^<q+?6moYJiAE*P}=b)!ry`<<`*zsp#enoPqg2~ClY"
        "lrR;HQ>zRe6SYbJ&VS?>QCtUoO<l^%8fpUAQ97v)_1qHySF8O*lP!0%pbSLgOTLrRmlZpr{abtAOzsB0VN}w5-W(#u&YY5YK"
        "K~;m{q$!Fy70Y4GU#8L2(P!7D&Z(&^INfMO-ZqsO3nR_nGUp9KUgmdGGi+ispK?rebbQv2a@P2;-NThLfRs9mFAX^T~_HlJ-"
        "00Vc9~4I}Hkdh`#~5=39HaX3x>>cN7c9wZ6Tj)6+|Cv8CGH@vS(>>AEcl`VU!;SS1*D3L^9jq>uv5A-G0zS&Y!n&rbB>WJCV"
        "$P=!oZt$tUv7P}%vpI4`qhH`sb%B0uyU;pu^N-emMtZyss+(W(cV{%+dXI8r`rk3RXWuaxy%ZlAUOdeh@yuMy^EsMF=3%upu"
        "Sw6<=zr**Io_(*rzwk+P+%3z~GX52N5dL>D=p`X(dv{F-cdl#h=_wiu>gLUT^D_MT&wr+1IAFZVFCRVB<EKxwzOi8qA2D!er"
        "7QWo0pmb=CNrJ%PqkiHHQrAo9o0@MW~yQT8PticJOtl^oUkrHdq`>s%Etc~WBZAF3o~(u+PY$dZN)M?HR6?M-hH5)7gji{k7"
        "Cwq1>pJRxpA4-3tPq?1FQf+s&z&>tG2Yev1;cCqfvbD*bA(vCCvfHdXM9L@j)Y7?p2Ks)n|$_Kse%P9H6k~-v+s!{eJ@Q4$M"
        ")?XR>a((gBJ0Ta+AyEWEHb^as4otbst8K6Og-MS=o!7xrB@ns#c_<>;E99gv0r;!VbFz^87rZs*H(4&e%h;0>jGQ5!E}l*{|"
        "adI*F=HmYWtIK)WTY;~xveDY1OoO1lW8Qzt|oiQGc1`Rni8r%X21{qCdQ}PbSn)fJB9VjtHv?SEM6iY+nO53`$gb3H@(QuLh"
        "NE!ezEX6o$hEe9Y)lj3?Q+CkR8hhaBvH5-yngKXBZaG3>B<oSP0<B|lks{Ka+gsXQ+tH_2PgSqCwX&L2e-O~=X-!dVn0&G`t"
        "a8~>WGAh|lct(wOjD?8Cn^+@ie@5u_M)ki)2g<w!Ikr=T4`u!XI=i~C-aHNB$$`gh?<>|a;cy`{qjN@gU%pfovYOV`p0Mwq-"
        "?HE6B~wxQi+%fYdJHTE0?<3+*ncEo6-lVq8f*v+My5#@=X1<(1A#)^f>TQNAQYW)|tmPeh)mb1yR$@x?Q(F9x{6AnYv>phmH"
        "V)C*mQ^6*jn(ij|I?O}^ITMdFw{aNIQ$7U0zHMjkZ0v1mx^t2u40ZCD~b<o!XvZC8dWo1kpEBD|NFX=iguWl{;H$kR(j6o`g"
        "Z!^xjw(j%qE2?Ziy<BIwEnDAj%E64koO%*}~1S&A=8H&(o)J(9D&t}!`)a^#ZxN<P;saz>39*xQ8Ps$IE4#Ks`$KiOmjuF*X"
        "A{x_dHrCPUiB|F{-MP7^d@5@1RX(3}<3B&6(}mL1MhtWue&zD3YSAf<$Qg_3cb|Wya6G2XtzAU|LH+h$eygxQs?(!0<2a>pH"
        "}8*iQLiW(NvTusOJkpW)1Z20Iv7zJl#!8`q)$HkOrda6p}nMyZG+yh!YC;r{0Ang5R|?cO;gmGJp}!$9cHLRol<gXR{8p&!;"
        "b_4-dBX=C86JP)eK1++1EhDKL7l4+vF*%u)5%TAAR(Zp=E47c#DCcL4befop<d2`Q2qPM$xtu0<iAP)5mydO-17&-MxQHF*0"
        "7KQn`9%g<7xVij}1Tl!FEf3BJEHrLEN}<`=|Bl*f#QgYwK08g%<QeEh@_@=+ebFT8o6i}O<@^BD^TPxMlnMJDpbJn|>}@<cq"
        "w18a2anhg3j4lXA0M!NS*LXNbL=g-8W8H?5LGgIHym5fIHwmd<vQmZ+2rvr8A@Yf5fHL7a$+Lk5BIL9;bn>_}v$wmgDpsKB!"
        "-MiIl-4wM?o;_A5LMXRO5Mb;w?DSlopp7b=xih>ptT8}aK{bsF)@WFPO)<?Fb6Nb-teN;=JY0kpJFXw3Udx@P1VsfonL3*Ur"
        ")kj`_0n{zE6jF>LrXTG*&K8Rx++%;^+O>F8UlhGNkoh*gsClLZX&FB-tg?)X7Bh~M*2tPxEP<iX^<TW3)Pm%zFjeg>TJO?q>"
        "*9+4vy*KJ(`cXmqSWyUzazvq96a{CrU3&s+Yx_D~enIxLMdN)R6Yri-L>qEyuj}ycUP6DXJIY;e0GdS6@fFUPsoJKeznZC8u"
        "opu`C4LA^7U63slVOj9UqvN3d%7meeY996_|YnKxe6t-A**6f>5Z@B#<)R?{XKjJ-3toGE%w&M&lg<CYagb8kq`UY@FnDseW"
        "^`ue67HDiBUm3Gy5kBt3unW9Bj4Lu{xgL9)Z@DUxw6=oD~Nd>T1J$4So7+uHUq{6ep(-48dR5PDPV=oHtiBVXt%9mPQ%^ShJ"
        "5X(4PjK`}+qhk%Jji={hMFLO|LZ*TyR2qLr-T*7ou{WB{v|dP?T>^&YuRcuU0g5|TuhX@&(L`Xl;!||<=M0*4oYF<Dudz3xV"
        "ZEz<t8Iuh8OIZ%!Wc=mA@Q@%`;4p)ug})ZV(n7YbQdVJ8I9XI!MN2aANgRPN+sip7xS9IB^#62;V}ykjHOA=UHUzOCboNR`C"
        "@T9e|;#)8MV@Y*%;feVA!X507W5`2zSOJMuLMD4Ft_&F%qZgaw^<tA*mp|=OM9iL$#Tz^v4b{gL4)PY6b#}6mk*#&bnitMcw"
        "XC0#M-8z~2Kk4JwjK${Pu*+3(7Gb*7EAg82nPPiZxJqDSJR-*l_n8<F06d&d$qc6YY4vALnPXQa>1zfz~x6_+s`3#z!D(b2O"
        "Dog7_iIt3LBYGZp_zG+ppN?o}^Mk|{+_1hhto;9RNNT)BM``}O!)-OMKDPQdV#>c1URU>*M%l-U|bK_NbBYwqlN#!#Iiw@e}"
        "UUO!O#f-MLRyFPobXlrvGQp&EU{&<V^GnS~6Ac>!{l(kwspx~B(YH|yi;DnPU{Na;xj;tBTSRD>6q*qL7}wmmQ@(&(6yXqDG"
        "sX`nJ@6Kb+h&XR3h-u#Vh_)l=~!`!$}WaN001BWNkl<Z!_|US#@yhyZ{M<t+d4U_UgqN#&oouH)6})C6)VV?8&5_<ORcBlfO"
        "ldcsI#&B;h^zSV)2Oirm<KUx!UM19MNYFAKGXE#19Ccf7zfx1}wud;5X?kKZ7(G9vP#t-ej!9(=$`0trUxvEDsNiMTU178J8"
        "ezj*jV+qjq!J<2c0-Bu>0oEa%fZS0v~+a-?@YwSp606rL}um;6f*NS+%V3qj2TPe51Awj!yN?!NuDvg>P#qSy(zh1_d)O^$o"
        "`<j^|Ld~sc^-cZmgKX~t3y1RErv0&5=RjNez1Eq3Brx)k82#=3XmCqHG%@pLF`Au<2s53KqTkHl)6OQfTk+_B+OOSB+;9qAD"
        "?5r)=IE_EyMWo>lC&>Q1C%mT|x)e-oeC2XkKmPHL4T++#dH3CS4IShE=@fZ9iZco={zYX;Vf5vfU+QoE=5OqP`}05lbF;#r`"
        "&)9GC>Hpjm<E->_%xYh+*z?=8s99&)^ILZH;52;j)Otpe73mpd9F6D_o8eDxdifNJTWn&QSJ(iN7)Q96D0-(TZz-lGn4#J;7"
        "F1?>*>oEnJW+v8Q*0z9V#3r%B-MVHfIq%Bmo5d5tS~h>JRV@BR`I2BBF3Arf@Q1Bb`((tx%kU@2Pd%sN1;r8B->bNz0uCO@O"
        "yptu>4fMpt`zb!kS*jdoYb6wdr`QgI;f+O>jq0IvlPwP-kEK6UUi;d^atZ5Z*MYftgDe4qI}t`CSL*AtP;GBSy4%hxjLtUR-"
        "@2Hl}KaMR4e+cUum5lg+EPEXG)<p2~a3_2Z*8j9(-HBzNfQLS0G`wPw<_XuQsHg)4**+_Be-oE56I$Ig%Fz&`_&ZgeE#hWLa"
        "-D7~`pe|E0r~Sb@Hx-?AjnvIJGa5tCGO<H7klWIa{^^$rFp4Fn$~b6l&#?PsVMAaF!PmH8_Bs|MeAa7sN_3M`q`t1We4S6WM"
        "7@@z{XcMY7Wsk8#E->eEQ`0-i#T_%<7?p}ZEQSi&vc<#HJ&2$lAubJt`gax-gxUk-}}LL)g3}F!JE=&q5%A!%9X0AzVF_<XQ"
        "QRZPoFB8&gtORUE@1aw2~h@onmx7Q8M8oh*sD0j)MnLKj2q!ZN;o1hz7C<K=NASF(uLoQ@E0UidP@$5{xo^(Xay1pcUn&tVE"
        "Fxxu2*c?#XfAkZ%g#m9?VFl3fJOgI=*G#-={K74^w8?b;NgKA5Uhu4}WHRyrC~tvk?Zt!0JQMj@-+^`fndt6E!~1&1uSwxO#"
        "|OOwIKgbF^8Jk-#=p=SM|ru~sT!-<7#Pw)X_)H$9Q&|tn`i>B4+9}9IQXDDmY_^V7{7V%$<2uX*43bDDeW;C9F(OyujhmDhF"
        "Yhxzc`^r}(<6C3XK{)#qv=On6*Q?cF%tmueO`twJW2z7c8b4YA8c@dWj$3F=gL%`riJ0kM!(L5L+xqA7V{ej<DO1cSzfn+Oq"
        "hO@@P%3JLbC6tT#A&msdgHMM7GRHQHQtF6Hx(n+%2H?oR($m+%otBIuJ-$sUdd}~e@`o$YqlQJX&OHi|0zWxAps-IJ=o&lPb"
        "T@p(&~Ch@4oY<vRQb!UDe9R>Qt&qW><AwtLX0Lfo`Q&^`v^D@sRt@ybkOh#>ltTLqUws9ad1R$$)z0maf%%@|>2ng=i??Rfn"
        "jt?6|KAHxzFQUDe2|W^XLdWly<m#BLM_|MhCucqpJ`Y_7x3$hsItfy2R67w1>%jOL<r`tZhG4K5z3>YFRGxoSKl@~?n{0T;;"
        "&vx@<AY6hZSyK#6ChA4Sw=6}V-x8lnV-npSYnQYMvOh;rY4!R0Pe25|B@kMMyP2{qs{sOVW8;i{z;ywq|I5m<F`SoO~Q5VC-"
        "u43`9{63;1+UBB;T%DRRo`_h|KnqW@PIDpe_Np}*C>HT68iklT({MUgVSUwdCs72l@j+<bUSBtb3PuzKf5vrr6oH_K)rvc4A"
        "n=1u5itcn0R(JeVjWAylvh#pO4S_JK?u32u;}1#gl0I&M-_<@d)1U5&#8FSIzWsy$17Rgys_uV=ZGfo09u5)QY3bJBSQ{-{*"
        "bnIZ|K>@iT>+Pe<n{XtT*0yOX>WoDE+_pNB=>?Hm_&T3g~Dyqc%j@NI-kL*OgUB+bdgoe0-?LxGRPHD%Y#3x7w<X>&i#dhN5"
        "u2%{OeybN6dDX52A!owSFM6^EUJoGDbCLUIA|Tez?zR2!k#jB?z_2Frs&A!mg)BgLg+4DJ_EM^BzS(Ko;OO}+Qtdsav-V~>{"
        "VGJf6(2%I4-eq$hN6mWm`XMbiRGu}g<yQ$hFE2b=znWBhH*70ajxb*CCS-U{(CVgJ|ToDr;^x23Tq!Woc<IDcYNz-{=c-`@J"
        "9K0!B7zLCsOKP+mcBor=#B`#oYT2?VStB2P^c}*hEKs-7tXQZnRYVnXalNZ4M$L*?&MNPrZHz{ajmb-pusUjux+<*Xw7OQ%a"
        "M(2@Y_73>|K%5!6Z!nbGo64KhAH$`tlLJ&Q9e9WaV2k?JNGsl8r%$&$#mvq#o~0%zxe&dQC3r+5F_Lv*gRwfGDgw7zm_|=Fe"
        "6=Nk@6maa<GPZkNDtywa$1d%Znq7-Xp&qEY@tXm-QV&RxGR=Co~aD+WTC-EZc#_IEZ3;;vXs)`Txjz(;rFB{7mf0%!s`2tFr"
        "E{qwj-cvxnr6oEd2}JF~MRX|)>d7=p128<6$Ufb0(f1RD_G|G}T+uL8VY84GC*uT~mqB#k6;h8&X3qmSykudKY!h`iHyo;Rb"
        "_kdrKQb#-NCWJJ8b_jf#ph0T=>q!I}<E^8towCip8zXqu}sDz039RD|%Eps0-&oc`2UOJ*d9f9}k^s{20k;OMgw=u=)QVx~s"
        "b3@~oqs0`~Y=p@?hEG0wj3m1<f?;_!GDhY@9epvc2{ka|CvQ~w&y%NA$gn0o{1_kno?kDI`<2J5M1WWST?yBs_<I$^&xe=5D"
        "G`(ppGj0D#P6x7t0Q8%V~I4deSI72*H&Ri0=T?7mAp<SpH$JrdnXo4NN$0aX_Ijild&JS@7%;^pME7Q5>3`;a}!6TpEu<wF)"
        "XiC#z!W@UDrWzWfidJuwypHPFKemq}G{j#Ag{ds3XbvNtyC`zmLh3<vzRWGV&2dQC^_zE^-V<&&ha9-JWzVt3vGJs*GeJZM3"
        "gUbH)_Ty7troG(-@igKHbDN%?vL;rS4@&rAWl+<N2=(5^Kxk$vAtovwLc3?2y!Vh{_-*OW!Z!i~VT)cuwn9*dfV#gu`kgw)k"
        "0+=lB_R)chZ2?kYkvb#<HWOm577N~Gfzu6l%Z{ymvZGBFX)Sf)~5<mHyzs6<xRB@14ElNX>h0MmqEV-o5!2+ssa%?)<$(aiD"
        "p2n7@8_r|ndSb(c@EhvIg+dm_5g?wVC0Rs!Za8Wq5DNhj3x2|f*zIPrCP|YJqDUd?o5STg=t5I3JH+$NrpH8(1?CWHyhOqXF"
        "~=Z$$f9*J_pc<ZSOjA^n#|F2y6AW78YgE`aYSz4Kx?_B^+KCEo&)Yn*LPRYY}L?gRmHfjoIk;h%&%gyyp4O=CCtvxvE(n|2<"
        "MAMFjM!G_me#sBQYkvY>rMKgjm)>bT-9<K@W%Z4pP%3DzO=6?5qX|Ol6C69DwaiknC_yK9OHz&kCZ^>><<{!Kv587GTxWqK9"
        "25h*UU%Vl0jG_7#?`0t$Hx2|I{8Ygwt(Q)!*8&&iO0eCkm_?Mq^<=*35%Z8Dre*dkC-?q&$gd>ZT75nI(b|9o+9tg3!xc~fo"
        "zPriDNdZUL_I<0m!?OZ52n8;EGDIgpfZ`ODwfy2{d#G(o0R`cLz?X@~^TRo2ZwV`p|PI`XZZKFHri8+&E5)q4FN<r0L4+p2m"
        "Xt_geAT&WvB$@OrEAVxPLuAt#C7oSqAkipzfGLfTM?=&)U1j%iDm@D~=NPiUXoOsN8To8ZHz-G`q5$)I+15mnr!;^|>!iNGo"
        "f5?h8{7yJP2OznZVg#_oRNy$s9@xDu~bMSnoJoc9px%)1_a_;cmzSr0)DioZCtg-$nTbrS>Hf<{W?}}+{5;*8`8nydu^0fB!"
        "<iOa`rVQk3Lk}ErgOu_`*S)o}8dnFJrk-MAV8R5+k5?RfF{N#3{~?PO!1IjY56}v1kgu3B~?`YU%s^Y&-jKRcR<u;Q}(7u}Q"
        "SNO@#r(Yz`dznvI`f$s5lQH%40=CP{oAH(dfWDdx&x|NFoH`!AC)FRAi`X89WQbYs%RpFMl_3_t$ykCps<``h1snT&Z>O6<z"
        ";eTXe%0NUJKhtFcy(Xe7^A0o>6V4yE13;bOCo}Y`~FE2-g38Zz&$$1s=1V<%&J_8dKGDm3k8fey<Vw}=ei^t7?&nY7}lxC-e"
        "ox}~qlL378_+v!lP-V%@Dwa+v`LHK*w8wSq@4rAk8iddGV>V<`GZHRv9#Uz9;@S$%s^{ADp6~6WQLp08tzE3Iui(os9^>-l6"
        "6t7G-3N|+_nz%zFdVCLW|DPua45Dat7HQAk1j66qNO=_jP4uG06{uhu(NG(L!GK~&HItpwpMNEe)f`Ojv3?y8aEbV`9i^rlc"
        "r;BB-w0Q_X)4V#rYYAJ$BP0X4DuX(PfPBV1&?|%qD`o6T*L1M=jlZ)JIxd$siqyqSI}nI;bI$j*Ixg(Nz7aicBG|&VxuZGt%"
        ")*!N`qEv?FbN2CKp%Qbp7vQQ-ze_=*^1qIer?FWP32i7V`}3MBp#J28ft%~Wqhz%ExFH*h}ROY=NYZQGbH>qQ7{k=LfdQF?f"
        ">S4WhdHkmiFd=(GoJ-nog5;<lhYu2Cl{r~SF1#k1EBlHuhK_IsIO(qOtEh-uFq3L$<^>04H-TSxkU;paA;PJCh1pj#ZeR{vH"
        "Vek1NDwVcyiUe$*oL?ajisAarI|zki>bAOri6$1QWKP#Tn=444D@^b`yIf>&&wQxW>L@Mq=TYe>Qm$#Kuw+Of)Qno-@p#{9+"
        "#R&>7k~3NN}?$D#LvJ2f(igiXvY(6$h;T$XXVPp?)Eidvp8Cuh6uLz<E_`;04h&}%k2+|qojKbuj?EKCucaR^<eu$xU*Z*Wa"
        "#Mh47L7HlN;)9vEe{4c&pMdcrl6E67cRrKAlmwnPR3Qmn_I`9E0%qNwi|3W5{B3pNVSia4N-%z<Xcf*;W9lSVF|4_rLiKK`;"
        "o9DW$UN2=^RUoh$l1vVfM2SKr0MyKf*c_hWzmIUaxh3p6TM$a8-oHdBoi|H8L6h+4DpQsIEH)$MlWfh?17AG`Nc45&CjSP`-"
        "0F&pthTx`Wskz~4nFtr`0jh53hn7B+@9@3ciF(>}m?-QgZPHdeGY(KcJWK>vU;!2xM;oHQ@XIG7YL3VFR?C{fXw2#Zmr6fE?"
        "Ll-;i>nLP0dOq2sl(#BU6K*!g6_f5%TnRX3D;mwJ<gEySKRp|x-~0=_eeWK2R+rF8`|+-wLao(+Gj|ma0xTkEZFPEy=y?Ofj"
        "RN}7IQqQ`vQ`wUMUrj;`0}KJeu)}zeqv0igzQK6s*Bi34XGFBQqRw9mGIHDhUjFD)RRltv?YjB)XYL{Esu(A;nB`*ytT7||L"
        "`{-;)h?msZExPx!x>OPy}c7vJwgc#4Rh1WITnBfA%q6zyHPp&olvhgLBK)2X#7Kghr4^8nsv$kZMjBd$eXKtped7%H>OZ`uP"
        "{gBnvn?zXYN&)H?JVj3B+T0e>itt9lE)i3>YwV;=USxK%*os*1|RIr1U;jycH0LU{MRcQKF7QESze1zY(zhP?sYL0kTd#EbF"
        "5lBGe~e7EnQU3c)=XU}kPR>!@&w~<dLkYJ1*4J6#i4goDPo;*Jg@RPWPz2gg+6x%*vt+a%-jSbnXuv2jV#vMF8IKY!HpK8=X"
        "z&||^^JFy!!}5Z>I=eu<R>9aA8756A2#YcTmJi98g;Bpr&M$J=B+mK0&qCW7VJVmpXmV`F5Q!&|PUc`o6PWreL`D<jMsoxc8"
        "IcdN;UG4y-Id5_fc|mp{>)-Pa4rdiu0zi_8>x6+tP^%_#_a)uejD{>Ti6YD2B=GRf9)RffgJ2^5To`Ch3qN<b{N61r7Cn17~"
        "$#BS6T$)=^U9@R$zK=z#d+V_mR4dy}mjmtfow5K3zy(P-o7;kl43{3H?`JeI?B>zAiglKls591g_^el1UX8D>r^7RvcOK!43"
        "?A4;hz#{KtQ+K>d5a_j~Hx5J$%2;&Bk$MC&9bZahxDhBmLs95KttBXF$Hr>_dF#{yB)@tiVt(z3)bpX8%Bb`h1gqhXnKIu&8"
        "jluS&A7|gnug<OQwbA;gHqo4j<rqUEeW@5T|Z57jzi{-)wTD1yd!4O)F7J^A)@Y1?B*%EgzyGWscd|(Nq$`DJjC7hnM&~>{="
        "6_V)B`q=yOT-dQdlWOxJC11zS&an5%b3`K{SnI@%`LMaOiI2O#P%w<9NjndqP0(;81Gmji4;7_`2w8D$jx45VF*d#GAmEHlQ"
        "9x$&Y=rK>K{l4wbv->h!?M87VRLUxCRkowlNJ<5^3M+s)GZ`_lv-@7Ys=_&+UR$ivLo5~+I6&@9xkXA<sTxO$YR=YQ9n3GyV"
        "*q}7{nxEBeu4L<Esjip$J-sCunqsNF`&KhXz0<CcICnxQ62QzJvek|NM^_%}2s-awF%pr{F2?6?Q#%FR}ZUj3(fxvl>1B78+"
        "hmv^-LZ<SHgc9F<drzB>dJqgYZH(<tg*nJx;?jhJIELHPf~ROIN5o37g-B*K_A8yOtKCZhne*TqsICH*G9#%H6&BtmRbzR8S"
        "k5iEENqn%?YC1nJ&lYk>>9SfGv(in*GfC(}0TfQa@+=;VgcRN!|qdjaP5T>pl@aCI$g@@$Y(MUO;liLH=)<1mmQ<OHBaB_Bv"
        "-~HX+QBwI=KmJ>|{W%`K`8M`mJj2JIeyp{&y}hNb_eX#8w>syYenrXec;aBGltI5oMSNnZY}D!;X-CxQ-`c(d*PY?wf(+FuR"
        "#w+=bxG_Og|;Uejq;iX10i*^IogaRGFV&R6a$~<kezjQn1*g&<8|8I2@6J#=12rrmlZ_AaX2#v^(rmwxc28566ZwF{21ub%h"
        "6AZAU|ruDe8T?4@8mW$ZhE2f(-NVqT??j8!@<kSVONEr9LNFlyh{dEsaa5uFuWgnNC!6g$ZRCQ#WpgTxLbFjSeF`{><`<k{K"
        "4OEC#rTaa|EVOJQq%A7Y1bGR3$@vROb~blb9FO)X4&v^(@6?u%mF8RLx`53!tGmg~wVpZ*+;T36F6-nZj|53x`ffB&-&R7k9"
        "DtYiP8j8Gz>ZZ8`xquEf666zV!g@wstB9}p~ltr{amUj;aSEnMdDX*85hOxu@+Sk?;cgdh9=_8&=>3SB6S<DJ4$(bNztGQz#"
        "h>g-U1bm#n3^ZwDmr-&$Gro5av1kx$c2P|PCZNR7|Krb}D5kUF(r(tI5xBBc68mvD?F*jq{x^OZemjb<zW5yRcvKC`uD^$QU"
        ";<xkj!Ytp=ot9!^&RBauIZi#+Clu}PyZ{iOIRwUQ5no}^7sT{-xLW7O<zkRI-g@RmqGuufpZd4Z^it7*oj-P8(nPG9Bie-h_"
        "G|fa4>E5VAt9R^(Tn?fQS!x@QwGdypzIKHin&I3X?$_@j1H^&s6D?#(Gt+XpF<r1=C3arzxq>?)9*K?HaO6McF}o@!|!ZU!G"
        "v-8>^it1$K?1DAqVYv)fTeX7~1OB=behqX`WE{L5#mhEmxAsA{&fwjqPnYNMgdH<XBJlPNbUxcmBDJpSS{dDiV*+r+5bK{^`"
        "2?&=yY%jamg9n^XajZ#@*NI!@zRgPPzaW;i22;ZC)4@n2CfLRq=k~OgXb9B2+X%7*H!-Yx2Q!1Ck^7;k>!62Lg4a@0i)l)^p"
        "kI9WaozCeqb$T>(9>{!@v|-|pwl=n;QS{>Jp4#UO5*%qU%jZaijFmPscLGys;WD2}L4ITN8qP1v66O8H<FBx}dkcYB8j)lXf"
        "p{7dJ0@EFEEq?CUW)$EVthh(M4C;{F&Ru1plNe567ZBADH^z2n2cu%Qq&o1)m!q@BM_FO3(hP^^Bwd?vYSf9(_*gOym4D>Nh"
        "xA;qYYWQz9e51ibY8sFz9nLVF2-1iQJq#Nei)3sj@ANv97RX#AfmDOvHZjlb>L3Z%@JJ(W6KDVnEVpanZf-yxd+T2xx5Ry6T"
        "K^qow#OHx#eE|IY<81-z#<P$D5AU^4GyD<W$Vf?<tvw7l_XPa@qLBTCBzk{Fa;uPvMzyPLgU741$%MZk3KU<#5wh`aP56c38"
        "pFS_=4wD9Omh#YeF{vBBUG175%m+2$h6<H({O`_LvQ9Y^Q^w|j#z8K(4Q9iv=VllD(NG%tUT+X9CcC=}71VLd&;z&}_gji8b"
        "KnTg8;d!U)$li$EB6iXUc&;~FXmtCqXa+a;BRC5nVuxUb*j=y<D^SFi34FvkQMw>xVG<^-K7g3t5`3W2stfbMfJ(hI&batFr"
        "qnF6iT{Zj3?>CeXEQ|TS`iE&mWg9?dmUgv49?+;21LuJSabR04C7`G=}26DuXOJk*nV{S9pTP0!7xfz4B12iu~HURG^EeT;)"
        "%Lv1VmGUqtokRYiHYZ8#po{`5?~XCML7#cBcoM9ig!yohTV%_e<Wn3y`#Y`3y<m{RdkJjQhB#layq%eJF7-fQ`CC4JE#YCjn"
        "%huQ8x!=cDn@0*kZIX;Wuw!JvDoHMO|ky>6NJ@VZ~GcA#Ss+S(D9rY9LqM@}&an5UXNT@nNz2?@i<_&k~nFr3a+?9FW8*MI9"
        "f7>s*J=Hj?>?+zvl4ZF{ue5Q#CLECrk-No9qHFbli6&8uaP+VTc^Sx7?oLu6(T*1!nE|ynTaCCg64j79kN?t54m#}$l6UkIU"
        "=ZKpv;~n>l($b379j_nn+hj7WjkeirXy2iH5R;X`(AA&pqL4Jg>s7uitDqzNg`-a<aTN9zS!^MDL<tEBj#6HO>zP`b4uy<CJ"
        "Y+(yA|!ged+!0JotlKAEA#>GxmYXY1YhYoM%!+skV1qG13r?g=4d)o45l+IZQsH)lElgBnHf=Y<jFScbdFRcCTuD1sbDmsB&"
        ";)Z5r{{SSy~bVh9gl5#%6MPi8H_b^>^{$!Rz??yYJ!NoqKrat#@$e#w}dm-bE}DL$BRc!WRw%CHO6EvjB0OAq3{!^C;X(F?C"
        "{f7uHw-qu&_}(ka4cM5~8m+*>2d-%*Fn8IL4;!-6YQEFusI$UTE%z_DZ$$y`PfBF6b(gzm_Z%#NHuNOYq>b-RZyM}2eZXU60"
        "U+-i0a@CT8}=8!KIg?D${zF5<dXh_{RYN~Y|>h@7*krO1q4qNKlQE!g%SCb`nw%OF6FfAv5Ey`Q<wI+zUBQB9$I>zZvudREK"
        "6AikFtZ%I2=FM9gWAE*~Kr{k;{oS|3CLc{k7|vac2XzF|LAQ2@sar$bwULXau$;>x*sUQw86!TKq2TjlEt^KuZA&CO=*$J@u"
        "(oFwVx0-5y#Y#?V>uOv8=Rtc)j(0YY;%n588&wBD>#JL<G67<r?F5ZG(@%8#bDgQ$=Rjav`hSub))0NMYp-Ofs=_3;XqX5iQ"
        "H}u%`y`S8^ufkV<r_=MB_BJ8u`4jKY*^|qEfAjLYwf-v9?^4_uuJJ8FnHpQ&IwQ=b;$fi*sSDoIw|nWEcp}uzYP<9)71s#~L"
        "|oY-}LvvvA=Ku(P>~)s=NT{p)AgSlShMowh#&>JI|M$I%{TD*7?!)*OF^sIpDG+(Oa1-RYppppgn9l22lpEG@@{)odd+o}gG"
        "-#pd=F_V)JC9ysU{pwAgTH=lHBA?snGQLd;eWVgU=8T<e-Zp4^%8cmHi*(qbytL_nTe4U=aj+C^xy|t~*8>`*@<1^iOU3Y|B"
        "EQQi~4xwmDRbV`wg+CO9BPC)23pu_a{>c+`TmY9BBMW~1@yHd^&0}qG4ArFwXRoKAN1ZVqU$@6j6)C+-C=^Q~UkG47p5WHCE"
        "qR7A05aftOfe>v{LHpREjr^@$t1{AA@?K@m@F|s@)$&^wrzE-*!dzjp2-*kFaPb0H{QV8Z@(>YK9diQ*vPWw?;3^o$V)t!H_"
        "qX6Km71RNnlWg|DAW<c?mA(x!~(~3^rro!;z~IDK!Fz>~Ij|ZRA_#j0D7bNczAC{t`&ULWTGVDs=PF>G#m6pCg@SqDr7JM-C"
        ")w7-9=q#0-YFZjp`FN2^KkQwROQP(b6$O9DunSjk&R=gCZp2{_6T?BV_~oO)NsO-AR92U}PvE#s>fFYxU76F5B|*7CQpwo+8"
        "$=uagvO3?FeWY}k;iIO1(QfEGqB*b7k6ePf!+M<kWWX@PYpTE%zA&!zKGsFUOgeV!oWS(72o5@%JL-KAyQv{-1&tb%!IcBbl"
        "K$y+|lyouFbynV#tDq<(Ap_22gdl?@b&-hK9J-p_POLfFBNrXY(J&!d=#!0Q9p#faEk$9uiA92b1T!&oMveg8zR?r|+DsA0I"
        "GkZPpP^c*BNk7hQLiJN&MI~>#<8mvuqmHmpaOQ#kV<&1Cl1Yz4LsQx^zcqF9WV|vHNq1JpOPZ<@*HF65LddeHhcLn>~b+S7l"
        "bEic`?~q6cmf9!i+*>dt;2E`EKmAdxeL0UwarZ;m#I#uvc+s-h%}L4`|{yV^89G`Nd-~BHJUyK_=1s`Dg+}qdw#canN_;d;j"
        "`7*xK2|`9%eLMgTh|001BWNkl<Z`}-On5+_+Kl%%&rJ-G7OsT9j;!^LyEzrTk{rGaX_g<7SLnarW-@i{f!2jVqt17jdFS&5m"
        "jo)hFUDP+@0#iB-|fw9v^Di%j1n-zwXvB9Ce)NrUc#bZ}d)$i-~84qa3XZ!rZ2%$F-d4>sGKin02Rs{-2$DRSUl4>Ttyp9Vt"
        "DMhZisrzm0U0mTR^<6AwmN9R%VJ)oc7?nNjuE$4B$HT~{ix>>b__EVMBAdf3mcoZ0eE2dpdSnbH$Fv=j&Kt+m5eg(Tfu3th!"
        "OmkUo>Fm`NvG8TqXi&Y;*nrTvAfeUdoj-`6H?E=SH8|Z!?x$S4M`$rB9aM7Y5JK^c8twrHru$qLyNPNfbh@vo?=*K=W;G+2x"
        "D}m(?-X2L?no@Tc1tg)`R=#(j#-|8aWZ-HWx|?l)Wi8tBB7Na``5HPFjt<0VY9}9vWG5x)9`8787YNs-PbY(Cc?J8fU`f74q"
        "y*Pp1ZJ%`P%K_B@}=0r(#w5iDF3%dG&mww94h(*JX0rb59v8qEqugEq367}BXQ-hA{nmI_H6A0J78cYAvU|Ng)G4J<DeMYtg"
        "3W;8PRKI(n4C}ROeL1EubV%T@!JD%X$w2sYU4p*HCg7l~ubIxE%Gxd!dB{bb00{{Itum53=dLL6D81W$;4x*Sz3ma2Ngpnpl"
        "Ihw(ZAH0rfi5`Ru*khEh2sZBH{HlSgdJ`9yWyF&ytgNo9lS0GKd^#)k6T2n(bROYA7@I4bsGe8goB5GRWl?LjWqQi2ebDR61"
        "eI(qZU~*x081NdVpLSyZ5&@*h^pRm9QgwJm?%YJ3Sw+Ga-2aX3@<vV`t5!Prx(ZA-Q7hp5m$m!NTjinD`M=px^XU>RWy2S>6"
        "<9fPoyishJk`HHz#U*O}W8n97(fbqbm|m#gNR$WaVKec%H)W(+MCELxLl?SR4mOM@mj)&$LiVW-w<PIueQF==emQWNh`bt<H"
        "`JD;4@`o*W#>9iY?hVC1?Ix?@${?UO-dK<E^pWng&s8{fjmpFY<3aCvP5Rw#zMufK^@b_tP08o^jn>iEN{PXeuSy_6mt9|V^"
        "gp(A0H7h;qQWF%FXpZVl3$sosyl7XBX9)HHg-Rbo8J&%QpgLG*oGsG;g^I!tK@f#InV@B*xP%IQBpPh~w1yR6of$?DC!(;Hg"
        "3w5Nknb>yJ2_xo<t!&C!{K~KVigd>KS`1YDJ>s1B@VaYUgdUTRT`n#{epUkcnZ*6*M?cbg^4L908UOz3@pyijV(B`La7PAnW"
        "AJON;7OIII4E%)jb=^fmun&z3~1!T;MVPRP^n)@f?+%wU^E^|c#_wFuRR*i6g>O^;;iZ@EiL2p>=gAzP3H3im(opPeJw9$<<"
        "Z#%2BRq=qy|mq=+-+pKdPdTOk#U;L&tM;c7j^J2`dpnvY3&vvqeBIM_3eTWx+)eWLn`&hlJH=9bPqSD6OsF@a#;sWS7SkfLc"
        "z`DCQiQ!H>wyuT9QlsFBe`+y?#bm|$_NFyia6T8>1KAP9Fl!Ym%r7$O`X1J@_~3ZFNmMj7#W(oUGe;=Qvl{2oqeFXW&@c^Zz"
        "Q+`fW5C3F&zIP!@!LVip4lnmd<w96(H4@i;kRBM>_T{&r7bZe6T;6}#{^!)5n7$O#Iv{zvf$qkv7NXF5@bhlZZ#v*ay1jTd|"
        "=F4=Llt>YD%;buiN<8jB01tOpG48d|W><sEvsXG~<^IT6`z)LRJlvNz!W4jB%uOTw$)tfJ5sHfnZ?;Hid8{7!!~_3(*r``LX"
        "x@mEm>EylRTBzg6?we0&$0Z%*ivbpZ!Wca;&yhg$pm}r#ukceOZZR!&wp0uf)-d5^QEygyNrF8-PNuj7|~b^Up#q=PK(9+Ir"
        "@%^@?{lvFpgX<uj8f!4B32KBgtf3>~OLox#_YC&vnoBK_(#M2v7Fq$*GY_pzrX63GV=1s>PF8OYOXiOJrz}P4>S-Kf^~VczF"
        ")*-MuGccd_4PdTp5B?1T{}$2d&$XpRNBrkS8cBXK3`?0SyfiM%xFPkV5Bfwxz)aN7-3yRL*m*NPbl0=FDvueO?xBW=%xl`6M"
        "foYWjleSUm?QdWn{vu!dGoB<Jh=(NEY#4ob`S+*>%tqSMJIQ;&5-^8t(Hx&b!h;6KI80PqRydY6cwf~$PAFD8B(#m~<<4MKV"
        "cwCbqcBnkzW06P}P5~sRkmb&`K)o<FEf~MJK?Z0gHgIrye1KRojTWuT=!!9(AWs*CcnrxbyGLUcpk!;4X()15z^5-JF#Nznc"
        "cd>CavFt>Cc55?x7_pS7|<rZtk;#s85yzK3p=#CGZ<sCUa9Ri8O`80Lv=4X*`h5UuP3iltJOrS-NcYe2s1VTT=;$5Q`+dZYn"
        "V<Pj7EJG2ZekZ4_>>2+c$QEH$6K!6s#nhOX(i1T$NGC=jB&@UOqRh@^Dc0a~$#OYtV<o!f`Z4F|&?mUwnqZe2P_SMoxz)WfN"
        "#R)FF)^Nof);zCt1apM2UvGUTO#H{odG@eIv@4|jg`Eqwg^11zsB$+C!y!oEAk$@wYXc;{OPTvc##afOqMGE$j5(#bed$%Mu"
        "?Prv*M*<>2Ar5N70_Yf;fE9lpHc>Kxd=#56`j2$V1=i*7kBV<{G;Lhe~4u@z@#~6@Nwz7t^vkUZEJv_L5U%E!L=Sd~gIM_ec"
        "qM>|(>&%f`N@HbX3q$`5wQfziCr+=6XVog!3nkpWdl$XSn(#rifN7Oo5e3-Q=~=`?g%D)d#y8Q8<o1VXbvk1CFep$vg(8qzy"
        "mkORYMV&RZjMo43V%EVn{?O70G*2y^hb^?BxJkfGcC~uI%1qr&7O;jE71-F5wb$CslOr}F4Iw=5idU*Web=bk!44*J#HZM^4"
        "$CCDct-R=amLJ?pO)&_N_b8W6G7*VTYomm%yE}!e`D&wN?68`V^$dFjWS+U`jFQ5c9&{Ws*^?)>XCgz4^uC9gn)g#EeIM32z"
        "c?%?^VU@H@t=o5!q$Z`-E&U?N668auRLezGby6_Lkc^pY_TP|QDB<*~BUrWlPX5n}?y=MY3sCL}jr1{=N>lQ$lZ*HL3K#pii"
        "CL;Sf^|1C>_>W}{DkJMHA;SYbP_uy->%I1SOG_|r7u#EY#m#li@ApTs57<FzI9X@va49Izgcs#6%jzNrpnE1$GG=NMeiA*ac"
        "`Db=h81xD5_R+V^qNUDMuNRGxU7VL*7Qe_M%48D=MSa-a-9r890P7noc$g`mKc3>OT#->Z$2v>P#LI;djM`{-+h`A326N#bq"
        "SLRz9ga|lXJm0jX$X>G*trY@eV9|LYcxbMn?rEqqOi7t6PkF(6Ij_c*D@K2p+Q!1z;q3{fs8C4hJm>e-JH%5cca3X@U<I5`e"
        "lwVv@CQjKSn`gSk6q4_Xo)}GP0le&<o5k58JBrNBu5l1G;q3JlK+E82xQ2F_NZ43&nytQY5m??~|QPZ|uX-$r(bH4<l0Jdrb"
        "a&2!tY{#`|M7{D}|(UCPn~k<Ay;Za3A*y1cqVF2AI8pCqW77@|4t-q<l1qgk(FI-2Tp(Fc*&$}lU9I3_nXPf~)(9#1*ngUre"
        "q<yy4;n~tFOU^3=uj0uFi_~Pl|!;BOSd4OX|@5?KsUVXgU5##H;%9eapx`GcDPfXO9OVjy+pF`sv77>(Pppv?uP+z03MYdu*"
        "7e_2hSV#b$eEtQV@0C#~(yq(s#$8@f(#6=<u^763^Cr4vwNI$g*G4>%QF2>aP9m3GR;*zcY-P2mnAd98RTL5E@ASKfgtJIy("
        "*p2Q(D|ZT)0*QIPbcCadD3M!%r{fQM3T*r?i7=uNx+*8<AJ-eCcP?x%2n(shOro$2ye%j%6K9DuF*&vDqoNBnNt)Nv9eC|5s"
        "pCV6ktkt$JppglEr**Sx2is#O<98Skl`w#hPjrCL;)7@1%^&MqhUUUxc=R#OrZ_Fj<(z(<y=p3&-S4mKZl9{s1EBgyPb5%7X"
        "+g+`DsMGBP~hoH#J)B&mgW3h%`PLHdMEjE%-$z1C0%U$`oE&K4e|oV>6LYWZpRw_y5?4WpSIDtQY_fgpfvJc&XogATni73%{"
        "U>yw#D)+z<(n23i0K3u(MY3&oTkjkWm_hWn;j$FlSTJ7=A-lV4$A*;YSokWIGacFnCvIz_)Vu;xZ1cH1o!x)}ShdSO!h_XjM"
        ">5L5>Dn*PILfjMN(qwuYSsKC+2#a9S@1szC*pEy+h?TV!42L<5vs0;ric+4tVm>SPn`ZM8)5!q4yKCCxPLB6f>~r5|H|+G{9"
        "8aEnrK!P#2lo&S`h<()?^5g1p|)vigp>0T!fW@?K7EE>e}H(15>)}%#>!P1c9g8rH)KWgf^fn2dPDS`DNA6?m(%cV1o6uc{~"
        "c_<gM;T!@b^Fc5Zl|kc=sFM#%IqDwaKq<U&rcF38keXxW`wnD){`PU*NTSuVFb~L@Bq7Yb%?mUDVMmH*xUfP)v#$1=Vszymt"
        "2utgkL>40n2dgmJe8E1pElbzt?nh!t{3q;r@BeegxdpiH7!Z{fik4^Xev6>L-4q=Yp)?H0Nd7tWMkl~fe3tBT@DJ~}!A`a>B"
        "W)6;QdYg+<w1UInd$cd6v>}gUe*33xK7pja$6GM>}jn*&5M=%kFKf><WMD1mH)X@vm8KK+msNy&6f1_VEV%F}`l$crkKwU!8"
        "Xen>Oia_mE%R-9E_N%MH!*D}RgyW((JKZ6C{vd_}dV5}y0ReYz;gA3CKg0U^I&R#1DCv*grDcsJIny6aecC{Hygr-bHsYL!o"
        "#bfD0EAynf+VXEGFSoHaWWuyqNtQU(IQ-kO)4<@j1&ih92J|H)DRn!NSLkyKR3q@{Cr+g!=HP9_o{V%b_R4$QJSyGgp3a^T3"
        ")-yj~^?UreG_RYrYp>ivgX-<ryUN_!vyMxp+y_tFO&bqQ}JKn37;uj;JJCVcU8SV$gUD9_CD)tC6wA;qNfG^xU36sB%&8&!p"
        "n5bHk0;?~}z5y;RA(rS;f!z%JlKf|!LOuRZY%VGM>gMq_pW2y8b3mF&=Vj*hXqvZ;|OkGWDQ<NV?X**udu2RF7>giow?I?|G"
        "3r*G^|u|If<gOg({Co-67Y)BEzDAsck_)}r{lhj2UpmlzQ)#WwhGD$SLZFvQ9J+S+nTgr=ePQl(@r-jwhvWN-SZ*1b^=omA1"
        "3ad|v5<h%ooCSRt2mKg=*q8|dqY1L~?Bs@_uIm`X3CFIEsa&ZKG#Fz>ueg~{5;9T@m#8b#)R_YEm|YXfC<JW-_V>-;AJ2pri"
        "%t!T(T>J384uO=52k$Tx~*)jq2BIDDLyot$aQ0LWep>GrXFA7vU!D2I;nevOe$_z9BI-EuimKY9(e8k10@0cH?pbCxROo@eR"
        "VH{^<jsKV;IT@QND+=30?xP5u{%v2kpul+Zaz|t%aG4JT&qSP;ZZ7v<uBaF)<epBSgDU+$R%{b~*%QGg*8^jh}14>xjL|xb!"
        "4r{&_+sjWw2=wA-N`9=n!f8VgaYj!DK`x@Jl0cx4hw7JK6XK7am1o18Nq;@5xk2P%{pBa2Hb*gM!)0>m}K>w0)}DquDXp<F("
        "zcqXfw(LjYT??X;FSj1_pzYw(zlL5c5q2lN_l}Z|ECNindFVJqZ5%yasq*7Q}UXqp+;}&B=Gukwtbv8%2TEY6tD%P)U;>F&9"
        "t|8a?{)-n#CE{?dDw=%od?uEbF$xT|@iWHKD>X>qe!!=AMcgOH{KApO<7n4A!bnc26NU+zy#WSOAM(U8PaKWi2xyY{gD{3bY"
        "dA-5I5Xa<YRZ|UnH@6THyY0}S*9joD1>skfov*{NAJ9idk<g7#_l$9D=P>`W9lmF_lZB0N3tp8JW>?*K3)s%4PMOS{mkUegL"
        "5!xCZR^6sf0_uQc&>qj8hCdsdMe^VaiIdJIhH}j99=GtxK}48HXCg>vcLB%SEXD#)3EzLzoR0YJCN0i5S*rr3WpW8}VpDq#%"
        "m=^0w#el3_{1Z|cAq2ZE3hN9VYYSYvmNLbiZ-luY&shJzMdhYm1?><|qF;Mf$2R>_O$+)Q&sq!<k)broC9A)6vGBZ7FuIJM9"
        "*hOvbATsRakWUdh<cWANJMJAily~z9U+1?9TFLC-r(co&MiTGqBa$ae5O*m6p>!p$zOq0~Ryn`24C)m4a;q99xoVBS@W(u^)"
        "Jiy|@d_&O*|BM0B#Z|kB%gzA#?RD(_%bP$jfiEkUxLsVwa%mUuy-$(JDn9?>1^lrDPB}^}U*hEC9LaDP_paZ>y&E?XK?sRp6"
        "v;>u(LfZH(+WQP>4(_gdjV^1V|{5IpY1(GBUeFpyA2de@GE=gh$oCpA&O*RF6wTAfIGK`<NX6E`ab&loA~JOKf>AhvF7PZg&"
        "gkQyMt^#gL<b9%k3Z^$>OwnA)Ezo3NENd;|lB9A`00&F3RU{uKLm}6CQ)0{plQus3nE|<eVebjy%t#H^XHjX$n?5GXbqRj<F"
        "(s4CfBo)QK8S)itvGrfa|ij8!f-vZx(FU}!-71j{!XEo`n|!{N~pE^B2|Ni3>tCKCjxU-`}#n}1B;<}NX2!>$-9oQcO$dEB~"
        "lM*;4=_ut2@*B+|FIkiIa$_!Hzfych^)Fk#nHWmxq83Q2mGxOP*Y_X+G{1T1LsSgy>hQ|&Rzvv(!v)Pcru+aX2HylN6m88TY"
        "Qg@djcRnRyNa4q3Q&ehIy+0QP6DYCQCR{uO>W=i~Z6aP*id6=WfnBmEPo5}vJbd_2-jZBAUZTir%jX!jOyngd&BMQ$pktCVj"
        "yWm*O1(CYRNsB~-IvlA3@W?^{9Oia1~GnqFX80-dG8epr7@luNeen5(2j*wl9BE(U)??#lwDyc<hSf+CxzA_WM0uzB?7-cio"
        "t{n+6Tw&m`z9;R6d;}n@roQvPQopib~o><(&q$<w^yGVonOX>|Q#q0WLFnDXnC*!Ph!XT+}a-DyH%6_ufKoql8MoE%}a*n?J"
        "+WwH1v)s;vf|9UNjr1~5fE!<Nk3)z$9wkdGxWb;qbaKSCiC6JYlK#+J_Qh+?~wF8b2|hC$jhjSv`&U?T?qbf^(ej0FyvrgIh"
        "vQ`q#M<XE=vV!*M~j2J;mqVVTafN}?os^k^?g)BnRu)1J$rijt!bj+k=B6c<no~ch&YxYnbRpHMsNpQKxQ7}!$WwjMRK9_~V"
        "M55k6e?nts5-@0(e5QMcnn-@1u|bQG$wmX}*+hRf+h(KC`e%pF86ZLdWx-vHB0rCvn=aR~$U75`;E6CM+<;wj=I@mL@sq%8b"
        "i9Tx-n+SizkPZpODZzcy)Kv6t&k9{#J&tDnVlXcW(42!{k$=y`mzfdcTZ!_laMj8GXGS3>Gxh*9hv)8q$=v<35XrR&aGW}Kh"
        "g>-N+${c=a&~!)~ClXg`hXCZKGVN>D&lj5Q(YN$Sw$rLMD8LrP531g-(wW27aW{S#`op*LfuD4mWF#geaLracq)b*clrROeZ"
        "~L2e7%mE`iM#jsyRg1O&#80cLY*g^}spR}!vciG{HiSv9yN;-Vr!X;Kb{1BuCoCq5Za2iZvu(qlP_UbAETA#Gxl*tz6}9^fo"
        "j2^xt_<G=(no87UA;;Y(!OeT3AO=&M2(PToAU#{ha=P32fNSfjA(Q{ZBRHKtdu)0OhS0-Z|xe?4ipCcRz;O6by_}=%vk2|kF"
        "z?_qr#YmEgAg?RC)53i%NJP9TDQm%NtoXHH@N!R*OpRB>5;qm4T^+@_nRppdVNC}70koQQkD0?}kxn}=LPjV?OH*@d>A_Nh{"
        "l(L#*tmXONu3g{ejgT-`D|9iK6c_LIl=KKW2K7l=|n!S)J)^LXJTeBkObsYM~ouwl;NPaW<ckW8m6A%IFFeaK2EfVL*@5=`s"
        "C7GhzxHZ#Dt~JCuTz=Q(<KDam1n-1T4PJ6uaA7vVLT|=h_U1g2L!=oejqhB4Kt+>D^t^8rxW17mn`nC!gUTKKKZ4Jp8(BBl8"
        "7Y&I`ja5T5!`Naut-Z`COU;zOm@RD<Ki^aMA)^Br9L_|F%ZI%X#lheW;IV-{w<>GlW6CCpeXotdB&NWph617|cxe-uI_SI0C"
        "KMk#R}jyuEIX$w{;gr+l47U&lXBZf9H0>@`ahZ8v4C&e>>6Q7OM{IaUagJ=72djsrjY$ILB8SS0n49`CM3hi1=LYarBhr+s0"
        "7>@c%E1Rq8Krry%x^oj@*ckR)DcO_xNQ)O%2Y>yOztqLszOjR)wUU6pn`>+GL?f<fdu;<-+gnIkVRgF_$u#KPMB5Fvb?F<}Z"
        "ke$P$9ywxupwI)n+c7oT4q=3G>>H4M6u40&(@5bVu9UO7r9&k*;L-JBW0msn0N$ShUS(mGN@ZdCHs4~?un^*byY(+ZiG<P>7"
        "n{QyHB>Iq<~(MnOp%AzlHvIf?za;^_?B8ZEoXRzx-|8EIdc8{s^&T5|wHLtLqz*l?d2VSYuYxta~Yp%ODdFX2=WpTpwn%!44"
        "p+H`D21LZFf2h@ed3C=AAo0-}yHMLH8lr!zyaXUT|_jMIzDV-yQZ_|~_+f!S=NF_h!bBIQt3CqGxQSQ5yVG*%{op4<f=p4AY"
        "82P-^+Mp@PIGkPZ99EW<HD{iDrUYSrb_;@%mkGbh}wiLLims6`Lx#Otv5B}f}6j1maR`7fuesO{R*`NKH1Z8<_tTJEi!twV*"
        "VUAJR`7oMZ@|qm8CEgdwg#LM*ZbMx(R%!I?qZux{8j>XlN8q}KJt;Hw5#1%o=Cu(EQs~%^{ev@{oP8|vL!;G{ZrSeImgwinL"
        "<l!_jri~J#gPP9<4MC<Rd;YYK`<7=)~y|^ZLMkqnaU^Oj3`(*#&Ri-d-rc(d98p{E{S+PiNb0L%g4uf{M8d&o}S<b-~UzIzj"
        "YVwY7;i8`I9;R^gsS5{O0$*gVS;uu|ihtu+zO4sCHWNs-xOJD{5v6Be#z}yIthJ2mOc!ZTQAh1jkcE<|L+!5eN<75~w^IDWN"
        "5E(drI0rY!hu3~4RMRzkopEksJk+~3>*oq!L{PDEBnB$66Cj=KY4lW3X5*g%iM$<Wn%_F4_pqY)KT*|j3pb~g<Z&mTggQ%7M"
        "bg;+E!d<cuYt?gCxdoI!$3NYL1!uQ;^)(yuMV}2wG)LJuR-$I7+!fiymH%(DEcJ{>)6a-<4;CzY*H<xL^;8uyH8BEc+yu`QP"
        "d<}p9WY1u@43zcdLvduGgD)&9yE5c+v#YWYe)Yza8bJyW1{DunH!nx1o?aRyIh453!*C+Jp!zZaAV6PLVfzx;zOf}jN2}LWE"
        "Ml_8xJvO|j<dtDDL(t+2|8U@N#<8i_Fig|NzhlR04?h1I5F1!&SN2wi<ndX4&yjKgOQkF{E;sSGMTg_Vr2g|o?w5!tWG%-3f"
        "{X+Wgb0vC~^-O)(0p13(-^BZ1t63wL5Km?X9=)$tRyFk=)qX((^y~-~+{yzxu16AZ!J3=hjVANLxWv&dc&VoK8vB2?*b*xHR"
        "`6mrM))%lOc5w-5`3By7!uMeZ|7u}ngfOeEnt72)ZUapT`C+K1#vc<tCRvjj`wR3({CAsjaZsOGe#&p?tFac{r%oBtLMAH69"
        "ie!bFwkMSZJk!_o<H_3OjGLxXTnd0z4_y#*XoWL-avn$5Qf`{=H&XFBl;qoX;L>2#m@qk`<W3rpXMqW@O=pO3j3K|uzF-r6h"
        "j$`5C@(Rn>wzUSNsW&kmlYGx8k`k3>N7RTrn+Xfg!F)1<%kd<ML@<n2n=G}tUwehJq_J^LAbXPMSe?|dDN0(+HY_o=ZG-|5j"
        "DuVcQ;dgfqD(b%9J!9v4pvu|@!IRRu(4T!O=pIQi)bt);sYHHw0;(2V}5qV(Zhpdt+#8NyT*q&V2Ma}dU}a}^BX@xFq}cT(m"
        "?Cv2%X*#kyut%h|{@^lf!fEdF)QI3D9h`)QLRKUBhdt;XJ#sxr&rl*M;SM!_C^|oVnY@bU>_z5BueFtj3mbUVnmQVuWVCiE%"
        "QHTD_0yEG&H-R`e3Y>pKXt3XVi%>iYc2b4>dK)Vh5vW%Ky5T*r;AU1^cg8}VD;_$7_=*k!Up79KzTlsI7-lL!4lD#+sY^&7C"
        "FL17qJy%C&QDPLjIbwFLq+jp*GGJv`r1P|Z6dlT1h?h0elBxt&NC6U6lja4{31DxaEDfBvQ^sqxE`^i{R6W*px)|Dy*e^Z99"
        ">=q^SSv-IK0ukc2VlgdrN+VR76}89P<(4+=XebOjZDF-o(m7yt%nFJ(Ed8ryk))~)c7;|-D_ANN#iV0$(Q-QI3>>&U!?NT3%"
        "79x~Dk7Um;o#s19VX37C9JJ);riV>xcB-SNadF_TBVR6d_mbf^<3IL#c**|moJ=Uhf!-*M7kiYn~4P%Bm*yjnmiujA<TG@wl"
        "foT!x#`40KHKH*)~kdG|~)nOc}z_$uXLwlJ{By;+AWdh$Tbt*)xRWtlEHKcc8H*uQM%HT9ppQ<x5!vF&X9WFu?Jg@_o68xzS"
        "N&-;fAK0;+PXNc@Btsjh2uo)&829?R@iY!??5KPSh1lmy}D<7+a}Vo>IJ;QKIOanbQLy$&Vcmm|wR|MNdrP~)N^Ym)+^d>*e"
        "EldUO%7T`#dtgeodF`D8|CdQL=Jn6$GyD;E`-yR4fW?LqpbF=7orbti^i`X6dzD*_?|By+WOy{w+wS%Ai{9}!PdCWUICq6fE"
        "001BWNkl<ZTgVntVox?&OPFB?Up{%JWQ|q#3}<k<4qA;ia;X&7cQ;XO*KzyyO&lE`VB{Mcyqnw8d3^BZ1IekhotBY2@cFT_O"
        "slK3fXt;#9$$R$0aC#@x|Ig<kre*7|M7pu<6nG&fBlVL#()0wL%0J6U%&qbUb}r4=gkUYr5yf`|M15c5id1!VaFrrj9hh_sh"
        "_u5T*AHl8dhRy{PeH?4&VJ(zlK)K!e4&$k4mT$fgpz6nUX8wdV2mb>YXmOnOH6tuo6q*c5y}H{0G}N6e~zaZ??O*JUB%rk(2"
        "->i6b-(zP5Euc%iGVi?f3xyz}ncIK8}(Ws4Oyit@Mb?V3(W&_*CgZ@Pr=oP<1ZeK3%wXS_~6j0diKH7OQp&uzH#A(F`y+O4j"
        "tdKM657BhBa;u%3B$gZYj2k~g@`6ODskwl}3n`7=2@)43s7=uZmEGDz`d0oH*yhQ4yb(%(=&?YBqI?H&zdh~t|+|T3j?rr{z"
        "_cAv_u4{IUh?k-?2)zl9&(08v_^`3FiM@j(eCOA`BYbb;{Md-VQjf3Q#Ym!@L7Y%jIaxrbO6Q6xdbNfC{qz*&+H80G8f$T*<"
        "N0IZBpmFJ(gJ4vGQN}0L^uY|Cr4T=YM8T-5ll&+&p!DW8*A&xl3|%iDMoDa@2MnejVm47oqM;nKKQu~4v!Hc$!lXnx?IoppC"
        "OWr3fIGo{%61VSOr3>(?%|rLX_?XnBw&KP$Tq4g)F-XI&BB3c=DxO4wGaRu)HQzoga-gT948lf`qRg#Z}qBAwh;rRX@hmO`4"
        "50j%E>TTu@E-)Tk=Xgyo!CQ+4)e>vMil7CSiY^Py91>X^58cT_ysB*Y|A=u)Ad?km(mjKq|j47wz(7?EXObDk&Sl8+CLRajC"
        "AgT*GNKukP&j@fPJeZ&2edYkOxdI>y_lrfPwJrd%+dio_UC<flFs{lzxY_Wa!_n*BaKJlJq;xY{QG@<d)f7UmLJqQXXX9xp^"
        "h(fHFAf#*($O4QubYaPD@P6oaOpMBAO_J&k9Rz8|#8G#zFY7TX^-mKV)k1s8csS8o3sC3F&n8F&M3p4sVSMYG?<1RwAs7NG)"
        "k_4}`NbSp7iH}eJa2YsMTHX2HP<me3$e<aKn3j>#{L=Z-hYJE^<8}W=~rlV8M7fc1Q5pG{oT)zFJ$oUyYHY>+CVy8G}EHY5{"
        "3gB#RpM{XEAAa|4Gt@W9)7h)us!}`^FAM5V0o;HZ6CCp&b@p>EkaSvrmh|sExZfc9H6|@#DYzTVNi*)B>(LRiv_UsmU*~;}i"
        "&>S*as!h0(0maA)@h2Av+RZ|@)-PvXr7k3@-fT|>kD!T0~AtXb0Wm=xDn)=C<|B+g>UB~m!ASBwF%<rAZgUX{ElZL&gr7S2!"
        "0NN2cc0vcEH2IHb&yO`YzD$0|Y!A=&zjvTo-?KbAaF)k`q<TsbFncvinbXBP!V2$8co81R19Kzw@5w2gqiC8MB6U&x0J603l"
        "6b~Q0fpX(ab8bo!aKkT9CW1O-$v8@d5>EC{RCRYMEi`IX6w*Zj0y!eQC|@ZlCAMTZo=WP2g^lDO!XX4X#&bq!^}D)06a<_HE"
        "Uc`Q@Y)-1B2!!zR!3&B0;>d6Ma-Gu5ESj3;qdrWNyO6fih?z7JZ?PEFr@{^Zt1B7%<9A&)iGdtevkY&!$zE{s<5oEK(nsfQp"
        "aU9?jjuZsa0EVULaRU;NhdYS`6)OMU@UUWBR=T&d!bz4kffn*j5<zW*y4~GOP^9lvM;DOum?uv8%~rA};FAojcgs*?H+xX>e"
        "`^fXe53*gFOjCdsT!m}v2u@!<)({>h*Gi2@aW|F?hpw_lD~%s9KD3XaF_F+0iJ<n`beM|>2XWfI3KGn-3bM4X6^=cA8Wy^L!"
        "8N_a7!Z;E+fhI08#$ty=C#FsG`$@+(X569r^8>^^#>q<D9W~-rO@9eUSXgn=FCR&;N_{V>*jp5=ljGY^s_|bp!Tf#W-8u0#p"
        "_~;S#UmQvUZ2PTk{KHTG5w~vK6xJb|N(=Kt<KMJzg3@XUR>TON4*eE-J>wqH?f1>tn0Ran(^zO8ovVYrx|+gkufK^=vxh;Wj"
        "*Jz==O6wImuCkUP@BmOpclVH#6L&n=?g3cBdC$EK_>I*2_Ag?Yxu!~yV59%jDh><72GJUVp?wEm)?8_|L>EJaR26QjX__0{1"
        "~@VIb2-UkO~Jx$$$4>{1Q@|OUP%^*h*(H+`m965=VSv9jT~EhThn{1GmvfacvbJeEL`zI*vl7?hv)hvXsSnU8)ylboy=hf+?"
        ")5uLz^2;)9H+L0`BXj|gI%6pUMh(JnH0Nk04{Expiqn43r_W;}AkgOD~K7GLg&og=PE;D7&zPw~Hg?`^cto=cyN>(j$<VLm}"
        "HFh`K1BZB{lB@F}=*SLv^1t^>mH~59tnf~2YX6B8VJZB3JOUC=y>!5k8ORuv`oMR*zM{n#Zmabh}#^&xO;>j4?Ss#^V6_H#_"
        "itw|^NZp7^ogH5S=8f5VJepVH?zof+GLQpLBaPT2kCebqKx?e|0=!Njx)rs>8fH;Qxf5zi(T~@0NH8NlDFV0O#oF46Vma|=7"
        "pLb~UdrR*@=T+%x8M4@o-bRr8G-R56VEhhpyz2+jxMxj;y9Qwfn8XhTXwF=%x6-;QDv*vfa~-ya+pYlk)tnby`|A<Qk|=jRQ"
        "gFY5H2>v?$l7y4d=%v_~FL4B%B_$2~Y9k==1`;p@Zw|C9GtVMhaNw^hU>WN{7Yi7>QH_m39-wYz8OiXGR0lws2$j9uA)!;@|"
        "w%4@F{OqRUADyOq2bRfG;H>T9guD0=I~LtcO03%n-0w;A(fnMB2cYE?gH0wS9_S~>*+5+5cLkp-J@!i)Z<)9v8u{6g`$!-<J"
        "IkXblKh4k5FcZ;J$?&%yORw|e1Pp3!_O2M^4eCTkjwZQv>*II=S1<FZw5p&)Muah8T6!ya}@w{gz=ZlUfwLhbnPmF+U*cU|I"
        "X`@=E+lRq;^G|j+`8gBuC>nKYlZ}vwr?mDttzqY!#~-4l-*_em2of5ZeD1$E*51blkAcIo&mKQfLD26{kxa(W>rK#V4Y0Ppg"
        "Jge-)00b-%PmP0G2YT1@L>N~MLKgFlH%BbBmVlW&07c(Z%K_t4<gEhtkcJE>_gyo*8hht-IB%=WK%KZGbuDW4*baswjbWd^r"
        "Pp9)|)84zKiHMjW0g@Ilg+jC;OC2wStZ9HLS0%qTlJ@ov%H@zxtK$Vs~Q$>!lLT4v+A|U;A~5oNlgfN|l=@oD^1yg62y_eD?"
        "Sk_{A@Njtp=9W(}LyHn6(3qFFOL4C|X4%8GfWnP_o=i{3miERE~ecd%4i(!wJ6k04|wB}~X96ghHHk&MAaH*-3X#&U5PYb)z"
        "wlpUQP8?4BHG}WQ>i=v4*s*Sp^YZS5LF}UM_Iv8nMatvK<^md3MmK2P%Br-@<`RQne%Zm&2dp!w8(mQV{S5#7$O=l%E%le2~"
        "FSS|~k!VyV<dsHEV}R1?5;nIsQCeQohAY!)cc_geo=9P4*|>K72JSp~L&=zIHH_Pyp<q!`Lp7M`cJyf!A28mDtQ>e;oCt7Bn"
        "X_d~%oxW6i%ozFhYOgjJB}$iVq+j8V4W50bT&k<-+&__(}C~}gHcC+Qod(vdmZsO@iKhviTuQ#K7FDDi7X^`66*D)f;rK2w8"
        "SA5*{kXpM7S{6^<=`uu>!xCka48pbpbpIKYy3U%j+SwPOqmiCjr^4YWR5Y;DI&?E)E_CD`_UFG!Ez3k`GS@jqmTN^D~I?^?B"
        "b=$Bv1jhg;+CQwN9Y;msEBm74H%WTJ(`0k~so8&!2)LQ&!~h@BhC7KFN9q)+pFc&&AgJtNVeM2T0|*QEEB&lhoWdXA4j{zMi"
        "Y1dYFVu_rRXpZ~>w(eF|EAe+mH4aOEbMRwElrCVD^p;*9&AAO|XJGnSRf9T-Z-g70$42T>9JbUq6_c@c}R=W+S*E5nVehU%H"
        "!tL!{q(Tu4IU1PG@c5&Taq{92`BVxgCr7AU))4dANRk5tKRRw7Kl}7!R9j8qO8?v6_#q~J2k$)k8t&e@35OtF0*L!VxV5H0*"
        "<?M{2VL}C7o}Vd_qKL%Es@2eTlbVK(YJH`){gF{Il<TM9-QM#q=FI2;0$^L_y;r8%T=V~DM1U?H#cSC8zg&~PKB*LUb}T0JK"
        "I~rxip*(+HMz9jT*=DFC^%g(lQ*^Q{smARe<czDakyB&_OH=|IMs5V+9tl4JI>J$ZE6ac!vIgrBYEopJMpVX)qqaN98tNU(U"
        "hlHY700s(C~PKkeIEEff=RwD|H1vu=)l1<3ctl?$Ay_XA?tJVK5)lJ~l0+^{{9b`O)r*Yy%Ii}!jlr~9Hi=pzsgU~O|niRJc"
        "<ZLD3}z_Yz)vQndk7Xix@_oja?MXfDKKCmbotE=F3toa@s?NAGftU0gHBME|Q$`rO{+)6nhMlhPkr_%(0hs2&E?yi{2VL0fc"
        "R9Z4jR!Rp=XF9L+LZtU7ix}dNC>+f5G@&>t6NaEAAo$S{H^z|?uvD6ph6BW7#KO^PsftvL5<^j}luB9?9G5dO<H&o^?;*fMo"
        "KT2<2faoEqy7L<dye%|9@`shh!IdebaD6AUHr;xJ2-stOihW+l{}swo}%6#V=0@#av`I5n+gVS)$XCz9l{w+VaF24Z*L>LRF"
        "F&r2i=sIp$;UA=WsBB|KWFj2dBrUvNGcOrtA|tk-Ses{-9(!I47n|2V?4BKwsF2?oDF3o;+a@8Papj-e7zjsf19gRx}P~hm#"
        "D%4s|BGJ>9pIx1uQe`NbIy_V-b*Twz2@I0`t=W=IfHa&@5ui^Fer=qZ9OKz}5HY`&nqDHvk$8BzkoeMoju+`C3&>_0z2yVcY"
        "^TPQ9em(44wW%4emZ9heS9oW8r8VM8PE5~CM5bS!hW8I=ib*-UmoXe)=4!{WoN0%w$#<DSNu9r|M<uD#`G&vJij7d88O=7Mo"
        "bn7GIQ5Za*I>FT{;Wt$bh7)}2o8QLsy+c%MO-W!8V&o1vk{t-{MS<RSx1)QDI(NJu$<$@nj^f0WV#()n*xcAc%!<KRKgW7Hj"
        "wYv)Jr|cv2SkNioguLZv}s^FjWCTFf^=A?<Uo6l?ks?<Z+!>jwM|STVSM@Fhge%%RW+TCrqHU_u(P#>H(z^z)up0<dJ)@_)W"
        "!F|_b>49_16Tk`T5U2R<*KwYZqsy7s7?n2)Q%p!j1-!%uwHj2EROclxqm!@ZuO<(p0-0ZQ2CaQq4BVDujT(umw<gJd+TZktX"
        "1EDlYR4En93cidT+iV_1=}x=v&T**;67(v#yuSTPEGP;<<c+U}fU`1A-%M6t5Dt`3BbFPB#0#uj!oWh^vm?YidpOrRR|jsgw"
        "YBup-{nGC{#5boc(r}0s}+(6sum@0=^e!!2B&oF?vXlji%0#Uzk8Wfxz?$MKFhHNq`f&oX!WN=a6WqD;y3zu|SPxw(enQ5q-"
        "wmD767qStD`}<0)h?7`Z%A0DEIxK!_;t&Hd)9l|QV<ypMa5c;<GDNuzOq6hRdku6t4Rw1md2W7lpl8He`8tUdaR^jyZsM|hf"
        "?K!lqSLLTS}P-;T~!y9?cmvz6-o$pF{k84)feSO7Jhnc6My%+-~A`H7B$*xH6>*H%sf7Jc=$a2%wv`b*cuAStBoBs{u?Vp+9"
        "Hvq$=BzG@!osyDH&tuiyJSKI35SPQ^b^c0<|<6_l}Kvc1+5+@$tFm7gbbiXSo017Vh48fZ2SAqvIE-*1BqSudEbNuAWKLhCq"
        "G!!#QLT8L5%^%tqKspjx}c?)5D(C^_n41<OaZ))0W0fs_lLT4d}ReE#@Ljq<+w@`*kRT?y1F0r25JexR|$JMX-U+js8>Tz+_"
        "dj;m%<qv1@UAnYVZqBZ(KmM<kLOT0@aV=KT@&LM6`^gTsAtuf%VdhiV==(;_0#x10(aS;vPd+;XWp@abZ?0)SZ?c@BajMli1"
        "Y%+oS+q>{}dRU7j&^$cBtkc6%E{pzY6^Hv@;r{MzeDUSyxS9@d)~?Ci_|DBc==9FSjP5!;ytVV1?#<O=MjP|-S6?DIoZ(5Oj"
        "&iGuL_C9JB!Nb=h5Y6^j;=0o^U*_;GDTcl-azB>3e_hE@b$+S&1P_CgfB$l4#qgWxI{V@Lq3~TeB!lbm(*={bYBdpA+^9@iJ"
        "Y>qNYY3!K$G*(qMJNKA{WOjK(?A+FbLvZxLJ|L&&P1+U@VI`Zu}I|@gW)H`kQN0ARu`*?g4XdtOnad{U@)pC1xcH(}kWPTbW"
        "E`)UDH6U4TMgdGIsvxV=&4tKfg$haBC85)tI`1w>*I^w|k(bny1|x8!z0obR~aM0e1Z2P%Cfr_%ujLvH+xQO2f;n<3AM2O;n"
        "Zrs-ll%EE^D9FL*Rk?hd#*ZO96*<064%7|~AkB5RvkWEdT4>#X~{XML$Z79*_=rdwRFzA><AsHedKO(}$h*B72sz)Na*Lr=D"
        "PF#%`uV33%Aue(4p`(P(bvi08F3&FEv<LdT1sl<zg={W^E=6OzBhaWIzZ6#t&E+y0wLUvI#`01Y|I7dMyO@6QcgRF6I1?W#-"
        "4T2?2|K3SBuSKoypSY@7KxEHpW*x8{3ZP9M<3$npMQdUsiZw2!bHz;u)M-)l8gQQL&d5{B4NzL{R_i*ssb!LI=${b6Ja(bcn"
        "zvom6vgn#bhjzP<&)8V$2(KUAXg}WRhIE#kgacsI#!(^(2O^eq}~_v(W%SC42)+e84asQ>=OY!5t-0&reS<vkb^TK%rND#;I"
        "XaGcVwAv$JOsLMDL|JbdFG`rWR05nLynHqpbEn7XAx0gZYKK`UrHJvrg2lnu^s0@SZ6h-I^ywnQRa17s~zhKezh1TPk=Ddh4"
        "g+}z#4#^y4HuA_a7do}kV1VVEC;oif^O(v65N0kr}I_R(o;tU6PvbT@VzkI55xxRUAK}e&TL<@<OvDf2+#XE~_%BWa2vFUzn"
        "t}i1V4PtYB4e??`*wgub6cdfG4JLg+{3-8|?Tr10qnV-37LrlKXm>#1<#d4N`8g(uEUHPWh)*#kn;@4#(3<1$_&~r`8e1ob3"
        "t3sggo?+NimK~uGKDu^dtGD8lcPg?`q?L<g=X@3eD?Wg5_x<4<a3<Y&jD+O76sk{z}e}k+F+7Jpu)Y=!;n;Lc6C_6@PjT!J`"
        "5nOMpNAz$_tR9O@J!JED4P5I6c_0C|cc)6t>w-AZCKr5Uft0J$s63v!c!#E6sc{FB^xh>u7Yc%uXF<8VM1*K-&~<VhnsTIS$"
        "%*adILtPGWc{50NVrBrCz!Bh8=MEX<sp;ZO#z!~=|G6EwOV*>$X~tVy%wvetwhp<!$Ql^T;YVyDK&=$5)+wEc`F@Y<udu(f*"
        "=&Um8tXS<iPM}tZ*wkr#MyqVYg{Tj7VJ1HEpQOIRYV3<(8!N^_^-$4lu!=&t~waU>iHxp*l444$o8w}YI>SIR3ssI6(6Z8j7"
        "5hG&pAP$b6t24$0z_G!z=T8v|+e#?9T?bc{DvpoO4aM3D;o|&U9Wu6g+09~*SYBS1$l?3%zpwAPkuZtzK&YmbOe~H8?s^-J*"
        "C~5dT$Y^)z6KW&LA-np$Hf#-q&^J0XbcK`4g)v?36p95oe3Am8(e67Z6-<H7=Th7Oxy^NWu?l^ftP_@%v`aEA`24$jb;PYDp"
        "{7K%Xc-_;p$^DKoeiuu@Jx2r`mWnp*6su!ftIWo<cH_5tyHeH>)<j&g+jJV)w>2Zr;3(a`^(ATi4L-b+Ns(D{v~STVhO(k4_"
        "OIOSf9ZW%UZtL{h?%#Od)olrOIYs-|b`(ozxYYpYl;7E#FMkxgZgT=+Ql+q4@>%Sb&Ok79lM8dAk9F4|RzPk!zC>nMha3$;*"
        "fH}MZoKE*5<M!DU>yKj9B>#-Dap$L*z2%Sa)u~Zz(tIO(&k$Kv42C&0HJb&^OOhY2R0IC-k@@f3^>6hqFhA6HqNmt5G%!xaM"
        "(`>2gW<^^}6tGp?K<}!K+uJvBa(ITGGsNEU5h}GhHda<qO6L%t1(1qz1Gz-Y?P5eD<M9x&aLm|xO(`HeLa)b;>p+Px1tlpkN"
        "&h|D4lhi<34$lPk>on!ejIhUsTsApu_|^VH;j6{2B+WC`s8PwPNo<Q2g2$6`mJklT3xh;V|9WeAwRk<*CIRObCd@r3FAWw{x"
        "X~9@u)whpL;e+q@-!2xk$)7a*X$U4_oQ!PRUf8og^lgB)SEG%t`@~cvvI6M!SYqzm46SyBKox9<X&DDfl|0CD@c;YZ}CJ!#8"
        "OKao3)lhDMZ180YG=a#TasFFOTHB9e&&Qpu$8l>Gl#d#@&0)9gBLrT5;HH^;l~)2GjAHwNPah8PeODF~2mB!z;ZkVNShFhX<"
        "9KcEQdmZ1v@62uEYjG+h&0gP{R`gl`5t12tK_fGNbud-)C;-xC0qI_27_r33a_g;JLwU{bo$O8bt=QEicTC}(^Frk-DCmeTx"
        "!N6n)_&)7JBv?$`l~~&8%1u0h>`l80VbXS67%BR(@IoG?-8IvA{C6{{jEZMxs+Vg9JgnqXYPTDP3?slz`w|%zT4{!k&1Z7Yr"
        "b<P;x<dD2EvKMop;q-mg_A=ao!51JcT?AAHK|%Kj$?P~(oes9YyOpZ3TNXHCFvT>CyE9ADjPyJ(U3JZ?rZPmD|w=6fsw@0DL"
        "s4sLX-Ji_uqZbWLNMGWj{0J2pSm-My%~-L$~9JC18#n-`H_+2nMa_hJphDoi!IvI9xdXo_kLMQZ1Df@OVwbtyXVXyux*bIKd"
        "zSNecx5MKp1RLkKjD1d0*^j_O6>P}^G$KvSwz<??#XVvPh38K_t?X=`>lIc|dwwAvA4_62mXe`pC;AQ-+JMsX{ZN}CJ@!q}-"
        ";Qk_OigLX%=0k(WyVI;Z0QJ{yIu2-paR<USA<8fc(QCFdm+XS<3+}PH`hj)}pMHKM6)MEO--O>;pvW3fpy*d9t#<4*JC7;b_"
        ")*jy4-qyW$@0(rIo4vRC$xnWz*?g?xMMoFq3ll-czZMjaoQU^SGODkC?IXSO&Mj@M<;<>efB&UEc=$lKZ{5)9N=9d=1vM{f3"
        "fJ3OO@!3NL80AOrQKI|IFsjA#`h!pL<_B?NXR$<2I`L|n)%YY_QMY}^$cxPc-U#F)2Qn9-J2?$ov2PrPg9*99V!NS6hXFrPm"
        "zF6y?Rsq4%QeIJ^Avn!FFssyteS1IygR3Z_?AqHC8kowbof~C2R5tR!_PytQ|TUUI8YzLWV|>w9$(uX+rroM}}--E@)WMb{r"
        "bQMe^i<Ki2D-7MG*=43>!*YexBW-Z)gPcEd#IxX5v26bNu0myXZRED_7*vN}CGvk_?)=-%7crh`IDVlW;nl1v%D%O4DDb7$K"
        "Qx8Y=DL}y^y7q4Ec(QGIjjhfjw|Fqg{s8}wkQmg9G{fBC`I;yoQatHAEnwlBw>e{NcE$MNaR*^5L{K}f{-hZHAET&?Gc4yQ`"
        "i3CJP$KtY8X*zh9i5a>vINdL1Y9b#J_M4G=x6?B1rOA9@s@b$#;Svo{9*2|)&w_wA8Ja45y#X0?phPmHL^5caS*7x+f)THRV"
        "XqMx`-7HF&yGykk^7O!rmQLpg~B>NzmOKR4cqGXMrI}rybcGU-EJ9w3q7#k|NY;$_MjP07Yf#9B!G}GahUwSd1FhN3lKUIDi"
        "SVQlKd`jfBBbxsZT%s)Dk;>PEh*pcfV^17rZH|JznpUd&Bq9I$KU*64(e{=C&{%+w)v<){voy$JvZ|OM*C*KvYS1NM@7igrN"
        "waC}=v-p62&SP{Wb9jhU0QW17w32T7I0kJp&Z<(18>T7~xf`D<O-y>5x+{rB!0@8j@r-*`$$K@ga1+Q{X0jE@mcu2l4Pf6q|"
        "W-f*am%`NkJWnJ(;>Xo`8(a2?MC$3m1;#A$pF);FPT;z$;@NZ&KZC=?{v)5H}EhBf-ul@65d3}DhPpa}wJ+}YhTsEcyZQa;a"
        "y;awT58hMztYnYZ>b5joj5QCqEf5CeRyvi|MWbdDP<OF2OJ=RT$VqeBsH!;|=-R!TMnhOnq|_;vwdfDDvA&{#CR*Lt(r#`?8"
        "Gl?6w_njfM4vx?s>72L70MTu$cDTDUEjK*_paVDU%)qed+N_78hBmmn|~*C2)s1srtCc)IRs&J(p>O-rifJr?VYa|X!@D`7_"
        ")Q>XENG5H{B}ZMqai)DKb{`5P63tk3k!Q>q#Q<ovT|$-tU-R6fbwK&Hyo1Cm}0h$#jVn^Y+!}=m>fo6dgp0q!kGor+ey5XD`"
        "vTC2F?xZ(Sn86e+w}+tNK(Vm&KQ$fqhgY{bGTbdspnwl*vly?*mX`v-?=w7N!W_IQGFyU^fEDv4Gi<aT1#r5GoO$TB%I$(iZ"
        "Y_7GF>Tp#om@kCs<P6vo)hl1uzf=4NBebmiE0iW_KSxXiuxbf|!Sm@Cfic$d0ti9c>G~~vTZI1urOjF3Lh@^%>#`|JVkfd0$"
        "*6S;q%BXr#vh{xF_6_y>Ep-PSOWs0$zq0APwZx1XGa6fKem$4gtt-2_wzH{t$ggp)rAZ$IbguMzO84*G(M?xR?m5Z3NA>Pdg"
        ";K-z7fSt^SVSojGIY5Z`e^l4>5MhBM3PWBl|R3x%#{tbKs5Q<7tq5;ADG+C=bt{d1d_v_mLQ9UV`0i(001BWNkl<Z;*QwGU="
        "*B3l5B|iOh_WraBz62XHTD+q!PvB#^$EQP`WYPE8alAhV70zt(NKiS?9!}G6)uC?h{MMh|#nzhscS55c7XS0j=e7>bL8PN5Z"
        "PtTUPX8lSX1zuGj6nCb?nw4<N;9snXUQXlUp&=XciWNK9vH)LXi8^_u?6|Kh*WKmDiwwSM>yeyB(=r0PXkdoN$B*Y3zmLDU~"
        "w>zHfp3&)I~+37SjpO4Je=;0$ME?2d&mDA>S&IS)r^e>zq*|o9j77SZKwRf;*)Eur`rB<=Co~{7^3lt6j7$^|!Zo`URVkc<c"
        ">RR3kX_Wc%xr}yqw@jamt_UK^3=<%&@!tKrrbzJe#Zz^AEp4pjwV7Sf;MKlX<9-wK=4@a%6>(nA_wVF>#3!@^a&f<t88clN&"
        "FP&V{y?t8L~Cn#BgKa~c=PCrER@b9%}l&esn|w%@a}zm^x%P_=mWW3ibtZFj0XDRi!b!%)hlb&F)^40K??YFbb74MpFP&SM|"
        "U-LjjhGUCWDIxs&H_yZwU)3_l<5#T`JM(Si{*^Bebh*w0L3qLXh}KmRhZ*W%(pSw9?QQ>zUq6(5e*>0jxU=!CGKa-O{6v9@x"
        "OZ;qjr7Z=0Q#Hnz4*gpTAfl}@S2LFRE=l}EOZ4hf5&$8L6qIw_W{8n9N!!1)~#N|cGOUcahhxvbZ3Ufb*Ohr>!{)23}!Dpho"
        "4V@It<OD!h!CS%n)Q$=DP-MM?mM)?`LraE0++t7`>=&a>6zzo+WP|!QO>`#1!k~um^Rym_C=XTlX@1WaOrBrkv{8m$qD&+Ht"
        "Rr+N5pmFdBu%EE0n+fs}TvsLs+Zv8LT4<zb46QN0M&rI}^`bU+)-;~>6vd7w5mBLVqy|$s^SQMhc@3DiLYBO;dqZw_K$S9b7"
        "j8w+eTv|5TDG8p4<#)@uA@!cF|9KiS%SjnpjQT?Pn<Tu@^B$3qb<ohknvLXfy3y>KmM^ZQF_^mBH3e7lSGf?ZOIqoYlLDMp("
        "pV%9Uh;Pgp=%X2oN}y$ss5jNZ<DMRYO+l&87vFcsyqONDelVI9`7+5>>?BV+w_1#wCI@PZI6(x)o0{dDge;@$~#mM@J`y+8i"
        "Gj6pv>Wjl@){)ND=MxOq)~{=fe#MdM+UU;!O__r3e3k$^r|;p9}Ge)^fMVF<NXZd_M@fZ1$XMV-&(OyCp_PqkJy{u7gMJ{QF"
        "8x!kk4+3664SmV#0JyYTARN+)i)m~cz*G!E`U&T&c<yu3-#z3p-6=h;^Wz!jLZ*6KdpSJ|}+Rl!C^~+zXI~}Py?kc*L6@CE2"
        "epffMYZ|tD>f&ctspxkfeWHvvC^w4X0iXWelV59|3@g90Zk(J4TUWIii7Ok9Dv?R)eAHI8)zbK)uhvOL`FL8>(M)IOMJ;?@&"
        "4YfMaz-c2uJ&-ImtQ{7-~8>*G!IDASU|y8T#ahmQ6NCv7=Kp}Iz*7_9VCo(3R31IZ0vEo1tC(Kke@@$ULe*CDpu2U1b>G_Hf"
        "1gX974#<KwDVyz&_es(|kfv$@H<4NI3}^<oty$x)4nrl*yXgmk1dLu?-c_LPhV6R-wrUpyTBXwk$QrmJ%53on^7H{Q0u2=nD"
        "tbnhn(*<3Bhy-q`k)EsI;{7w0-TIkrL#X`(<dVo50ioRcxx3KnS-lgNSa&wApu!1v|<!FpqI4#bJqL8~fA9QHdTZW2}EF$f^"
        "VF0vk=>Omwo!T}Tegvh_Uy=kW6UgS`)?K(fVLXoyD=+L4!lxH@#VTfoDBr0y*8F-ZOa8#$qr$(TLa}*7R4Q&F>W?CMywL5UB"
        "mu3d#eYxf?Cs9acw6(gfdpB=scVk1lTdP`0#})Fr6!g2bv$3js@7>eJwO!r2`<?>jlH(9?*?LMuBkEx(*BdDlCm{<NSstsvW"
        "^ba-kTx}426RT;mXN(H9O}GOHUZn)x9{rq&D$!U74`Pbo>>dRV?-%{b}Jk+jLxC&@R~qun$4Cu*c==j>h0dX&d$!wzHet|SJ"
        "|x7xpBNPSt|=`-!+l1AYq2C#6+yykxz2kmjgo$F<K`f<2<Ly1_zAxa4Hs4t8!t;rco-^H>?u?hpgEiC>)O&_yU?scgj)Aceq"
        "tdrV{h<(&Y8Pg@z~myTA8)did~>O^))suI*m2LJ>5t0q5H5b2J5Uok5~0=y0&HLE7G4)hC}k)SbIm6pca(80xfes9vvWs{44"
        "CrZZ`i+F^JB`$xyZX<<n)KnsZ`U<=Q)TC1pBs_6R78@hl0JyY~&2qV9m)4g}@nUx)9Hxuh5V3@}Duvj`hkQNjBI^ah>YOXw*"
        "oPLj*^{VEBxfUm7ttJENA+&Di0OIWvdDqhs&4y!bWg<#M+&ZrgHJEwj_r=tYwDju5Q+@RD*VJiOjl>C=|Ns8$ztQjigFn>uY"
        "um=Dc=hZ=KmFOyw7a%pf@sKBL_L1}{O|r=AH4UzzW43#m_}DH9@kI5_?g}u9%=i^t|BWjDdgATt35@o#dK6SQ^XV01Y4cSTx"
        "&b4il&oljeF|PhGw&}@FGs{sAUH{Zk?SJO&=zebWF6}LBA2^JL91Slab1ehLY&z*d!7bCsXr~f=4p*!>>73G8NOEci&NFHLt"
        "z>eU0WrL*nL(u?~*+HJOjJP{17O;kqH>XFi1Cgi?{T#_opcD_xwQtKoGSpAMoZx?{;?N~`O%XlPeV)E)KA^D-O_IqKK3h-KT"
        "z5u8<vYM0yA!-h*>(=0Kc>L;hVmrZHw+7&JQ&NzG`5m6!;u?ZM7XzWC`B+PBere%be>gdLiBC{V)l#C~J-sxJ~A-A4Wo5>hC"
        "77p<7@DiiPPGUKp^lgfeDaud;iITqRotj*MsN|a}k_w@;q1kY*i%QAboUvqFciy>cNZ6~rms(rdrAcS4PXuV`>t}OG4bieYE"
        "7-)$>PpV6i;$TxA=FFHNdi0VL6R~P?t@cvDFg7^BCyM8B3iQy1Hcud&B)<p>g$)DnEd?@fA~X7vZz$yKagbc_k85=;yHkDAw"
        "7Xa2H#swZj#u6mMz<+%fv9B&uS%?ve($@)OC7ZQLo?BaDui>-M-I+kLmF`hJ<#QbJs4aWyMAjYvI6a+}XXRLg8mxSzTAXzHc"
        "6BB=n##ti?<|p$8A&Q-9FW`qq_8F66n!gRy?{;&0WgwG@dbw10SFawwsAMmKKX(g7%TETpsZnnDozr(TVR7`gaNP!Yt%IqaG"
        "6qUAr=a52&Dt*bgeyD;xKo?q$cNOQMGE4g(IE_(8C(D>cjFP<vY@GHHuYDnz%`l@3Yl?W=BjVK1n@Zep$=KV@Tu9;gu{;Pkh"
        "rr)Dsx39mdPW8=qA1dh!>&^bLRudW3x&xIeb*(4T`s~>=ZA23q(pE1F6xc}V;P^x*dktm0QQHT9^pF3M_Uotmli&TG{-=NSF"
        "RkTSEKM~XHq^^+=%jvXIz@1PE|?T<cN7hU9n(pK4<>ljI%qq4h<jzp7#u9ik&rLJVkf9D2})2ZHBO9|vw})FZLna_c$mFl-+"
        "X*mvMXx0``WqUQ#PGdG6YY}u_FHuzFpG5zCy*2tOBw#<eu|;A@5Q^P|iUIeSy7ghVMSVRouK55L6H=a(_#ZNQ7vc+k~9Ykn2"
        "P~rdkiptF}^6?1_9fbb?+aO8HEGQ_NCe<1{fJ<NXIQd#2&2XP%sJX4u<IRZ<)=J;(l=!i!@)`5n<xCd%Q?nidyrD>y%XIw1@"
        "Yb(C^NwZ5^VR5E7D=oCGzZbyrmBZ+f-bf{<|Zt;&|s(D^g<G3LI3@_ub7I37Zaq}6*e4K8{W)hyO;}pV>%&XV0l}zp!x(S&)"
        "mJTVFS=Hv+rVU(q7hWA7o+#!=d^l(lPz(5<y|HPvO-5KA!QI2M$46&W<6hS^D@mA<CSof1#zt1f*N0!3iaV&2N2ishggp_c9"
        "XYqPpPgdr?29wqx_3_juV2YnSiM%&hK914s2a0|ri-B!!=-XnZtubp+v%unTte0*$t_4ZC{AxUQZVGz&6`)1%_g;2U_C}MMO"
        "&T$sIDsI3*}-=^!qGP#z~cd0lG#M7l1JHOLhJU9Uq~c$n3RG-USBd&Sd)5CIb;(`GTO|Z3QEK`8y13bd}p&liMG#WY1hSyir"
        "}*+0};+AL-$PNBYaZ{J-?~fBX0HxIFs)x4y4G`h!2Rz1V6rErA|%2m0DaAFF(NZtt$?+!DWWZ=lms(QL8OYZ>ic+0xy2t|*s"
        "58tYvBepTU!N0Dei?%~Xy6QaQkDvW1+B@=mVhBr)D+oA0^qTv+Z6!pl0K;5B(#Lz@O7q>}FT9WN<SF0=Qdj0a1lHsT+J)E5v"
        "bp7g%wO)}935C6;rv`tx)vDWcC<O<_hu;-YkJw`H_e^J%mR2%Jt!8KP{PBa$AHjK8PldITh}i~gb^03nf?B=5VdkF@>KpaCX"
        ";5X;Dc!hw#UMaXg&`tvi?ME8yJfKI7r*>mSJt=n(Yue7jwV$tR&;!HBu~hzi&jbHeqA>|ysc4irss#R^x=nJ*V8XwYB-uJlg"
        "=AogN0LTw&nH(&7gK`b4RrrW2Ft1OC^<x7h1{ZR6M`1$&LKRnyCPHh6A-}TTUm+t*^>WHD&?M(PTj}-GVFtfNLsm$fH;~rfR"
        "#cm90(7wEa;gx5~=oGd6ulo<gF5&K9rVAMmO-=&07H=%QLtqc>5vJG5Rr9F<%&DgVr+Q40v0856fDCKCh^hO1X<%4V`gB4%o"
        "5E5Bx32J+<d(z&VqZtiX>5RK}rTGe^Iu9?TH)M`$Byt_h-1xMBGHf`cD8o|45u5Q0$2L=fqTsi_8JVWf8fQLbNydI3oJBlap"
        "dc@!wPLtcjFKsGRZfl!y;9xG@>vuGo^%bBk8TTo>mei|*r|J$Ha)%ZgPWpQO`juH+0B_>~xN~LOw8qxgHgr*{SX=A!&%d-oi"
        "D2pVL%@t02a#$TM1gAd{Ri(m91hf?FQ>B%Xhg}J){@sr8kip9cW8lwMDTf~T+!P%Z}sng@)Ny!`O+$Lyf*oJK8M2s7mq{j;r"
        "kD*Wdan>YX-uuRjVqV7gev-thGdogLc}L-Ce8ZcwT&;#{<>F(7n^{*c4@}Q6&5;5QM|g)<vnHv-5qmTWFLGRjXa7H$YMXly$"
        "CGZ(nFM1BIql(p55@Ghya#Z=}LSS-<$z7n-|#IzB7v`Kvd&cJqcw9dvpvW%DT=9wWR-ayM5znbc4I=BG$j+O!^r0jkkcmshP"
        "e3gK>bS_7@EZmL#pY46Rk+>3x#S9i6ycWV3R{++ve_T?9rESNmWsApobPhLGyfn>0BZigL};-Jx2XdX~#?9~rG_^zUhpnmxM"
        "A6iTP)ybZYn?;@VDrzsf>MaIp_8WTl(S2oC5Z)bW|MgpGxR7h=*3-wY)N1xsDO9u_U(>ig(8ckEzWc2oXnSi%TdQ08_|b>@i"
        "@*5S*7`UqU#Mll3-r~c1`ZK>1+|+UrE(cHrfqdKP-G>lUp@b&!YKr0yPCNA@+Z7{b@oQ1h)ZXKmU36tY|zI%Gv*7eLefqpG@"
        "TCZkip7`YIZh*XURI68fueBGI&I}$!_HkBoPRjFeQZKR<o<1KWxa_eD2mosjdbnU~edRx)eWM*F@h;M>Onq)E<uig9uq$fv>"
        "c~m<EF(1cGEAImBr<(mF!F$~*}d#=&B;kX+w9QStR8u1qJIFsw9p{3@+f^WdH9D4%1@zP+(w8j<7vNX5dL3J0tcmlfBENX#^"
        "-F3!(vLM;+S8J#Bq?~){Ns=0e+$#*Ccuwg9X53Sp9BxD5oP$Xhh5R$7Q(|-XpEZtU|u54zszL~dc3jrH0W$A)}nS#YK5>Ak7"
        "21qz8-+k|0YrD}-3c1}%d40-;Lt?Z6zGJV^(j3F+@mMYt>L*jh(O)BpM)D;dQ4mK62EOJKtwiFAy1a6=2U4e}X|p3{Fg>GzW"
        "_>g{`x0vV@c%}=%ZXgarNo4Q`_lcp?`v}WM4tIj<Au+$sGHAq+-R%aA6wFsj)pay&DCN`c<$D~{F6tf3eQ;G?RVZ+cOo6_@9"
        "BdF_Z16y<(ZF_N`%ZixYKQ@H)yKatjZs98-JUa;|t)k3Ms#%R=2KV>CAY5sZ>n2Zr{+=tJ@k5+h(^m7`0R=yiqWOUR_Hb-%v"
        "A8Pun+Fq|jKNz*OyFRj21~<?%xkK}o-?WW=wlJL?*D8VaM|RxRrrAAX<#{<t+nyU)yNCbyB(i@g`Bb=wA<MALqK^V?rH#}>L"
        "*cwvTvVSVr0-_xJ|$A1P4pzZv&4&NTB+vw^$-~6^VS2i?g_iXL;J3Y1QEsNDBM<@FH^T+z<|KpGJ-~M<1gEp^R)!+U6?=>EG"
        "b?f@JwzqQHSW9bbGjDcujb_OR^-Mmq77+!8pG}*RVHJQCC`q+?7ktXlz(_ExckbQM&ib06pxJax+iNQ-ofUNF)=hQkoXls|C"
        "dRt!`jzWCKR!1!{OF*dtGnB}efzqBC4fBLUQ_)+*UZdUR#z1c$1JxQwI=Ev7EMgq8wgpKEgA~i)UD_D?ydZYPtrk;sScyO-{"
        "|x-K&AJ3#@Z<KSb>{?#~CT6r`)L4O*f=7nX5mVD;A3B^zc;aa9p>q-ZF92^_30N7eR{!6YeixKi4eiQFlI2YGXxp^q_`rt*v"
        "YuXXEVj!loM<O<d_S`m;a%&$PC-sZO`6YQ1hPE69ntl@;r;(*mV!#6eFF7P|$6<p@XgeHn?*<q#WXimq-w=gqBcZSQQ`=zF`"
        "@QFbN&6#)@dZQxvBdZy0!2p@;GLoS=M_7<c+;9TQr!7T|uKAdSW8mn7xXwYnH+8;QRBh!hs(SG)epW7HM)#I=~G||mOIHtER"
        "Uu!+RV#)4BsjOP7Wk>|(we9{;^-kBkG|>t=IX%_qUp_WI2czAIR9u}_*C1>>&EOGO1w0x#WJji5gCVmB;huq#VLDBA@Ai<WV"
        "%33e4V4|lU}v#%aCUngOUB^Bc>^xZQKAmImCnZH@?d~FQK@`kP7OD2-mw<jlc&%0@X<p>qA^o_M(LbB{inZrtbjkHn>Wzy%I"
        "oOhRP}np$kXsiu3x#P^|f`q|NbLuMbOq`17TG~2IP2ZGFb^y#T1v5U_&T|hr=+!+qZADw|Ah^(}E-98;{w#0Cong*xA|E_3J"
        "m4PN($KpZ;8b^EZF3w{Q1#e0*eW<8ryAMx&)hg9*~Ek+9L$;o5P1xQ~2fES|@=VF;V0puIa(xpJ=J`KeXpB(x-Sz}a6se(YH"
        "Bcs#1r9i{9rx=>!PdcCf^zJR84xBid6_&0j-a$h%Y+)*~SW>OcJ8GroA*KBnE+I2R0LhWu#7o`g$pu)p|=)00%*I+P_+vBx$"
        "9>eo301{Txt($kuHR8#a&#Wz%&#tLls_GX%|I`Yf-R&K1tY?jU&N_u;eONeFrBT)K*{SNShIzeiY;4Olcgyby>DA*`s+`gyT"
        "va-r)6wynUhcisUa_E_Ci28X@<xMF0KZo}AF)j7t5T_}UTv$}8mLlg+JtJe)mJv2)8o&cC>6$2a&ChZ5a{O~x1POut1beRw6"
        "U4`ibhmxw9Fdi+S;~0dhmfBe)N$NYgyy8726eEbgGsJVtzgKOw{bP4dr|E?XN3;ZAY%KSH~Ac6T+rt5{pG`*oDLk(m2T$UlY"
        "tJ#;lDN^4onimxU>+;zOf3Km{=3dVgqz4odH|{i&>J;XoFKL&#nODT46)FFwAfX7xf{$k781<o|EW@}%obpn-tQXOQF3c>)2"
        "S8^_N)5SfgJqXk0cfa4Cy+om#|cjyPiJX47Ot)DqnD%6IBQ9InA7vrh5h$tYD5-<%ax93v&g`ouVATY@Q$jXthW0MvP2Q)G3"
        "BDj)Xr$rwQI-Q6y)@^WUyv}4DC?Di|pU*%^ia3fC+*!~RgKA<31}!uO&0KC90zl#-h4vgW3>^sQHM`cyP*m?<yQO?Qg|~wSJ"
        "-QGhYvUy%38msm)1V`fbx-G-<3rmYYBn6mH69_=s8N5SNe}MxNE7}ZDH7iM1M5&Q*=NWp{4|Rxye>paCmQxAT3x%Y(eYCS#x"
        "1Ay<O^!%a;e;ghB8v8H&HGTRw5eIWZ_o3(>7@$+Q77YSsTQb^P>YTyaBmGGhM&Ft)0!RdV_`%F~0&4?%_oJQCsmuNLO#}n1s"
        "V@(U;3NP$=e7B8@&LXEnmqV;ihm+ss>mIGXho4B}b=xG+{E;ZZPzPU2A8*VonP)hvn2tR&1$1i#rVf4`Qo0gBr<uUP?s49E;"
        "=s6fD`2x(iM6^?D7uGwvyT*q1YT)pvBff#zt6WzFVTet7rF{c~s0zY{8k-qco?`bW&rWR;^D5g|AtxrDs#1J!(GALA#?h#j~"
        "5az7k-rmuNAAO>4eDhnDcR;J!++Np<=fBo>zWa%O=bIlYnWA;t(qPn4Bm(C;Z*oL%+A6h%BC(``VWch`erTi7(_p{^yiD?g{"
        "k)dXnN`<fIx?9JhkI5q?k9Vl`)}u0r)Qi-yr@COmjDQq7!(C4M(Cz+CUd5d^kGlgsCU$@4dkn|6}Bntpy|9ugFbbJQ+fXQ-I"
        "X8lNt%q@?N+JXw@Pjr2y34ADVB)o==elaxDDm9k+Xrs;mi1ZVO^A)M$%4%Vp`3v=>FYzRW6qG;@L}saH)(&K&x)IE*f<`{P+"
        "_SM5TKF>wo*1N~a~QW;fMo_H=rBp<1<}POGQg?W<;B&H;0BO53Jl<X?h2it{`Mb{v%wUTALXsWZ9f_tVP-G9Q~(2tl6jr_(v"
        "*^T-A`fgciLz1~(h5;I;%t=_U5WgBWHOCCrXve^}zE{evIibfNfOcxqY=4yBPIy@q|=$fY2&c?b{vKhrgVXJyNeN2t##$(H`"
        "tvUjk#iA`ZG;Z3Bwl?$Ys$DeHY4<H*gM@74#?HWM@Rjuq;~bILpobFhhYeO|LJpPuRtrlWuYA}|U;u6=!vs?7GibSZRVtNj!"
        "VwZE2;E@FIJwsp;o+b-z^N0UE#R3t|G*9wCPk^XQAQ?i5OCoGFde$Tf1n5NJu>|(Hd?2Rmt;`&a>MaMo4M5OjC8nvtZ*o)_0"
        "??!{4td;8b%K8G<qr(EBfPq_>XL=hI`ZPW3KHsQAF+uy?oFRT4j8nV9w!#Hk3j1HufJd5@w}RGd>mfknf{)22u0d-~OKd>_7"
        "c8-M|07);8AlSAX?yEOAPuvNp|V<L_qW0q1~2j6@5r4xVg?&xV~bb6?Ojs`$SUsco%zeRf#jch@JVPZvgdW(@{|QN@#KO{b`"
        "0L)LHFdfeF9)nI^xM@x%^UzJMB(82fa-&eI#*Yl?@EzpO8QEPFZofgd@f{CN^v!b;KC>G!_aX%p;gW^@nB_-ksLl6lTSFh|E"
        "0%(G^hsSoH5_B-mB|*m+nZb_j%?&kMZ3}YIWJ<61_7n(3Y?Al(op+VWtjgmH>gecPZdX8u2d5fAY8QdqrPuq%+B-hgS+!=CU"
        "Npel!;vb@rY>qt%|K#%Bh?yxHQR{Tj#aHQbvlyU7tlZZXaBve)vtf!n?{yBK0A{a9l$|XFHTR?b<Z_)V`x1#b$Esm5bKNtqF"
        "P(uQg1%BVz1HfDYLewjjLDeV|*ni%BI}LmSWkQ@*6v9_J)e3^LmcGk342^0*M@5C3J(B`~p3NBeR@{gyU#Q({E)xd<~}wrEj"
        "h$Ngc_OsmQmS@p%L&(ct2`heJVoTmt;ZY8YRuKb8rg!eN;#q+Xx-ZVHjHI)T`wZd1_qFnlr78niaIGfcqK!EY1NGzpKx{~?K"
        "l?Ejm0Yl}eFz;yhQi)NmHe2s(w8e7wu=}%FR8h;M<4Vr5c_+r@cAZpB%sbg)ENTig><t>S4(j6Wo1tHf81ld6h9dw&(N*k4H"
        "ahV1>M&|ZhDGJfinwiKb=t(FLwj#ocUqrYYE&I986EH~x)Z0NJH`ccm4@5O@4K*LmG=<YgD-9l^JE+OjtzjQ>px@RN?N*W~3"
        "Itv+F@53jtKA-HIL0oBM2j{o@y?kdCC>9Tl4-mzzea_CcdtLL4<Fvw=;WD0r(j*U+$Ler7>(8HP1Wj8m5BwEjD<8=IH<fsn0"
        "FE~);`{r8uhfgy{?Bp_)xykNP*B?E9)sWT4k+mX0^GMlP^F)(3jgcS0olxG(`)zD__*DP}Cz=V4=BdqKRuPmv^eEd#HA=B6n"
        "!6>`F|-MO$-sUlUhPk+@%DG0avrw2@di;yJfT`bfssEg7Qdzj5Wd_TIj=P7hR}JGXADKj<6UTCc)wy=P*<?|t~8K7aZ|!B|L"
        "Llp4G~-Mn>I<MCYk`zKmo-_jrc!5`U_=vm=hu}Iv281DCj_a7R^4G@JQf`Vd<Q^@L?75S_|zz41y)72z0@pwqjUi@5}J89F%"
        "tTalRFNQ_|0<k?fKGwxWRmBpWkEtTzj0XLM&d!^vRtKuqy880V7lxFhLwD=uO&emW)~Y%^JGHpTy1#etU3)$}H<Ial_ujF>`"
        "uMb<YPn%&DHHeXvoD`KF(i*Y^5DUTx+vBR72Dr0Xf%Ri5Y<L_RqoRR-QHfa*GNYSLG3oWhkx>5?MHlqKpxp&q1MLJSKe?$@B"
        "jYq7`glC<V2Zt+Qj6jnr_{>t86Bx^^I*MGi&<VN8ix#-m!lD^Iz-nr;knPJDtg?)@-VTmXh18VzsKXQduh->pClzw7YxFVD{"
        "sKGc9Hw6IM0b3Z}opQQf_BPhUQMVm^75dR>Rd2>ea-^7R{y#v`4c0r~ZGTwfIl001BWNkl<ZeqPcLclQY~k&#-|o_+Q;i9)5"
        "^P%M^IKEG~<Zne_1L$1;2SS4!&$<a);YSR)PpAU!_HDL^`JDN@wCJ@KthC(1OT-1>K{;)coff1RFAPPYiLDKURb-HciORVp1"
        "DHsXq<8OY$4!qAk{nU^KMDC{jk+#;hHE1z{>o%p{E&&lJoEAhVs`agHhlAl^swrw>pTM4-ZqIbnc<wAvf-5S?1XTPCA+WQUA"
        "T5FbfsPUUEXgv@HIEw2rU@!iiBsLey8|6FK|u3bbXnqU3S{%C9WbC`5Jze4?d>1x>tDyK(xpTqZM+f|Vl<3@8>Gppisxk&&#"
        "H<>l3K}a+NSvY^QT6t^m{|r)<pIL=?A!41b^BROfT}BdCdemdiZ>FHYz@wj(WK>gfLUR*0{93awIa4?f@xFr!%Hywz=VWiLt"
        "2>hDGOwHyh<QBD5pE38LU26V4PG*8?sOfy$=RrjBa?LcR8T#yxP%gyE?mmjHK;;Ep!d#^#RNC@>S~2NSj1B=~u?8eMg}v_cs"
        "efJc~6w=*;kSQ0y4A4znvSTdv#J`6~+CEQ34OdVbWO40<MCr`fAM<0J^Xa?<_k3RaqTKTkExeo6?d|#1pL`O#lhVn51%HY8}"
        "ckkNkCJ9ITZfp07_K%JXY0j^#%NGc%a8|NCw!c@<a4=PW2nst_t<f<q=#a#a^$0S=^w)H%TBoCndP9|ZTfN~_l}20Ts)HDic"
        "+^`1^#)UUe12_Ty`uHa4fFGR`tpU!By!D~UY;In7WT`XjHxvnsXZLpv?v@IiWx(tdR>*;O_iC3>a-1+^V6~q`4vhewD9{CO{"
        "X=SFH~u?w10f6NIa>+`2`I}1&!}Sg$xpk*J#Mzp#$*_!588;Q-rkrygrW-35H9e)(&(WET-n1kxC^lCj<v3i9<($WRHDBD-o"
        "U|`{|~8W-9HY5t0yH$8_4|v9$wV3>&}Ikk>d(B)Xw^%nAfQ$&~qddhBajexNI?K8jw3rg#VWTYk<*B!YnY>~~4bNQ;oj@OZU"
        "AoqYjsj!EmDU0;d~V#)*^LS%YeE}P~?!x3l>#2U2L=m%aTVS4s_Xswbl(iva~3d#U$iwQon1T)3>jybw;rf>*4@*7wV^-Vek"
        "&Mj-7vjsaNv>tc1cC9#~@WB~@SQ!dMEOBg>>N<OKqP5JrZrr%1SUja_rESHl+vQg#yQ*@fVF?$5P|!gT^W+`!Jv`;^U?ya;D"
        "AEUGT6uE~F)T-y(bVUOjjZ{ZS<;y_%7EdHsebT#f1u>Bs7b9TFU}k;1fl1ubp|RmyDGI9m{=&Ej4JGRo3$5R2Y$~<?r;^L1H"
        "sjpDv`|T+O>}r$RoO5P;ND2{JKiLZ06SCSjgmOQrV0Z0E0<SJ<!E*-wJJVQaFq*pT{~O=mB26c2$K7{BV!8f4r~kN=k`r(xj"
        "!Hzj$f7ofLk=TncZrxmc^jiw0e#g-fw$Os9oY>qs!1@&3d2tZVh+*)ye*DP=NQqX=~e1D#!zj6O7;qQ?h%I@j)%Yi1-*k)AP"
        "NWW^++xYi_R#8Z+jz=KMqYH^w&GoBM2E3@V5_H2D|{^W9bi`_3?eW6ybptY^I;_#`5w02wOiUJzlLK4MGhsCQzd{xnCP8X$)"
        "-o8Fnvkp29eI{hdC3_i7ylgIGMFe|*Vv6TM0!_CAq9n2)3;^yO9vb@15YTCXL99b-O9lfWz5n2mPL9v?<jWU&`2HvIdP7!x4"
        "SG}gM`6vMALwRMIyh?>nDS!3p!GcWdL++(^#1mb_$1_WRMacovFeSMqF%om7j7+*E|qE}-Mf3w$nmDNm4)lY#)#Wt+p4$q<n"
        "zb+(?9tW%NAe0d~FbAsb1IH!y_egSv9&{6RG4z(Y{#8Z)kmO%eXK2Tb`a2tm=zJVp?0@(C+rGUcY{;=PzCuI`?LOUn^^?Ho<"
        "{fG>-$12TL9}8!k5!q9ha~C~^c0=Tayfx97sfB#EmxI+j>MyhF={q>G@)!3pZYVQQOjFjfarak*x}l0*m;?(N$H6^mv2d@>j"
        "tpAMn!0Ey0Gu0%4XE7z~+`t2LKbN?NM;t>_j&vkHoXmC4Xu{-OV2Dk6Mc&nX_tBwh72ZQ&%d{pRxfQF_7531mJg)$s)dU|H}"
        "1~p?)EJJt9nBHmMIXW_Mo9a3{KetIKDr8!4hIG*iFfuVp#7=*k0E{1=>BQg-Nj72vle9AkG6eaF1%&fr(RAM6qLDnLQwSukT"
        "3fJiSg?ti?|$d|);fFpdS98;in{2lbcTjTk_;CMB}Ia9#p6lcxPC+DX9atHaB(;clPRVo11c8J?I1G|#RVG|VyN5N8YH~D#*"
        "0$Xl0;gM^y$&LqZLR?k;G$TV_gp)zHfhn+VqvHyV~8|(aV=FOtJ-ZgSI4(&-4spg^qcxGXR1DH~*glgvWHm41e=`Y(^sw4@l"
        "CS={wdOEsbWQt+TTWVG;;31|ig7MtSXe(Eh8{o2GqJDOC&|16d$Z1qJALhgLySqyXI$vO|H8lC)>gbBe}n+#2QVE4$n3v|EO"
        "7L-^+7tsA#YZ>LtR*uV=YP%fLcgA;ogh|9EwIfyOcl=RWZpP2aP-0d}f1CAVT_6`gkh{rM-4(IZC1G=cdk8`U#oH$$<T3{T="
        "0iVW<wWDlL65#WyO}l(JRi{5PWQ~0{B(X)Nz~?pIWNvjupMCy?_KuHCqUN|#R0{%b(4*w`y2c)9>UQa(!cYY|c@94iGP^Gx("
        "*krq6x7t`GXBa*rKIylO{IEG`-OrDFt*rB-M-qrzUlr9NSfm@t>se+7-!6DRx8%7Wb&0^o0XjTScZar`x)QE25tE}<VVHxf&"
        "u}LUE_AEVWfDp_4r+fzB<>fwH-_L8=a1B%t4-J>ND9q1GT}+&=H1Zkb)$K_9+6g$-B3d%qFaW=+kp%`7mASB_SiRq6LK>+i$"
        "c7*}F@mZ25hY2Kz1TvagUdr~&SU6@kzdm;z+~(@tbRGLe={r<6#i3<YF=l8nVu2`ix3Gw|)$muO)jl>>Lp^!j{`wHf>$$kL>"
        "OHVKM<<s}ly|6tgO<eGzw^-ppT4LNQ7^V6a}`|NYQefdU5heuYF4Dd!I_6{csx&yj@{T<bcb^YqskImSeM1Q{U=%UilbNrMS"
        "ZVkq~wz;isrrPjW><mY0_nc(Q-iK55Micdize(KsW7^8BacC-2`#XeFdA#Y|qZ=8&eCN*$*?~7Ucl*^GOjKzPRcv%rZge%7E"
        "wq+KbCBm$x1kZ2m-tR%2twx4j0s=2%dGWIPS17i>pLd>QLdJh&SdT0*kt5oCkXFginT(qs6r8{OJBV{jt`t^J`Kh$L!pc1x_"
        "ZNjishO;|BGr({lQ%IHeS?T+Y28&`p9&~7$n=--8ICMqMgE+1Op91TJ=e+13Mi9LlEl)dH?*&FN~m1QupD<pXjH*`nm2ueBa"
        "Jz_B6!<F%At-9-nifR;^j=Cy}EyiP&|ch9Ee?$p~jV5=^)ftgNhBacwjJkR+%Wr{|WiQ7lhpU4;`vMUx(R{cg=%+-KxOob#L"
        "FFCI&)QK#eMQ@b<Q!CqO12Z-gO*%nl_UN&@`b&j+bYn1=b9!C*^t`RatbrQjq6>G!uIm2f6-hJ1eUpkvrCY!ZAc6MGiG!{-g"
        "2{vdg9g%c;RjqPgi3aZ{mM|7uEknKW6K4%X11@<UZN`4YC$V5a&B0Xd{z&;)KnwR=r{$)+!MH{~e4DoHK<AL5Z9=99ve0Xxf"
        "IKsm@f+8#YkzOgJh9fcw)DlbCuX67)B{4W8=D)7#p8C6ofQh&f4y(j;qLAg8`q^JcIWn8BSS#MhMPd!48BIGTG4xt-ZLe0G("
        "tcpFlB}9;I!!+YaA+QWD}hB+|alOOi;k_AghN5KtSRnXb=m*CMqV}bmtw^0>lYzDL$tvq%{V_Tt{CGT_Fg%?UqVsC#n|DY~p"
        "5RC8w)bcT9ikq*&0)x3A1F{PD9VDxMXU&*XG%YsYvXt#VDH4ra7&<9b1S#j~^B@0dFQ!Er>Au$Y^E6o+TM)iTQ{0wBieAYoK"
        "Be9cFa61))W&AKHTBs45kbiO*hwk^Ivzhl#*=!>DY?+<v)KMp>WGX>~OP0|0KOoukS&~DaMs+0{Spe?h#vtyf+#n`Af47sdU"
        "s<u(-^|OJVeEC#&@7^;qILS%92C+VDh$3ppOakEpht&m11Oo}6a8%K)Rzt5|y|AgR<Ksj7nxDhnsZ>fT7SD8keri9X#luIwP"
        "tphvh~K4hH;>3##niY#I{2E;L5lc4Z4+XJcLPU+;0R}p=`;9hXhKcxe>0K9<1IgeeDHrs&ZyLA0doDh4kWfDa>$s#8N>J(jv"
        "z@M2npl<aCB&YPDZrKD<&oi8VD*_x~SOtCCIaG*=vsf8$k%KQ>tqm8oYKrAW%CtOm01S^4O4UP@G@=`j`6V?|faEY{uGcpgk"
        "CjQ+y?p6e&ZUoD>YPpc({yqos?E8bb?k8ViL}rxoqNwkv6`m3=^vg-hoPg;Z-}p|#N5O=31te>Tu)J~5P+sWf5+!G{Se4i?Y"
        ">^PNMO6fJKLiT_wHUOzW3N_*JVz%^BJEvLisx!TjAsmDiC3A@L%d`vHimd|XY5d#h(pW>O6<aevwtZDz`NU!$aX#e=oq&e72"
        "h0}9W@<$fKM*F7|g#%2CIpgU_EI=X$1!J8%_tW81GS;7BoqFANZ&_muLNPIn%@1EYD*rA^@@;w;@^26c2(QknJ^f+WudT*~k"
        "^DRTz9G_Mmq(5Ez!F6an6aa#-OdG?Pe&Tos&Z%YN@kKa`A8y$pcZ>`%+IGo8#p47gR^CS58maPJ05fRLgEfEpV&KkZp)wBV="
        "-#)n#qd<y_sR-SL>5Mh-Y9_>1^62@Vs88B0>5%`1oBC81`ygD=S%BhvOk;>t3ahn@GeI!0dd1IIGt<s_2kW(4cq8UZ8!;^`Z"
        "zwg1`omM$P~YQax~p8nv1>R@O{I3&aL(H_#M{DTX;V@@vMy4f;YhEM&<?sj6C|sbDCktt(emYvMcXwju-NctlHwvxz1C7|>6"
        "kL|C%M*HcT3`AE_{nmOy0zXJiMo`9R|4@dRrgGai*5!bv~*2o)Hf8n!4pf{ddQU;kn>~ooJSvKit{B?$7P39o+6m4@mgE+-$"
        "pCjYpLyI$$(#q9q3dSLwcMT{=Br@{(BHG(K(&wK&GulA8+|qfes^h|iCNo;<eziM8l`e2dsi|D58;XrVx*HB&Dr0Es#YIKu#"
        "j?d{&dhMor~SRRjsQE8>@JsScJjO^{Ful@YJ~NG?bO-nsh!E#3l`7MtVK@?9<U`84QX|AO&dE~IztC=1i%o`zyI6MbyC=OXf"
        "Hmma)v^=t<wT33YCJjg@`zD`Sk3>xSFOuFdmvK0<pModaS+uH>UT+a9*i;tVm+2!K9_W>3;eZqPsE}snzbv<q2p!a_iaiw>m"
        "y4>+H0qiwi_<r|NYlPDf-mP%IJF&70S?w!VHT)ZI1Yib9Mcfc=HYF4qSnZ*_fLyH|Ft=)ZCOrsKit@#^uHUn-YfGat)TDksg"
        "oI@mwae7I2D7m=^o*W%#0?r!Jx{OC+`4A{|4^#x5j>&kjYp7p@sM|^^~+ouN=d0lfoy1lFJXsWZ*Gj&T%ZM}0#0bf{!^Aiio"
        "v_`n0WVpjlUr!!?W|MsMZO5~TNkTBmfX&KeF*h%?v*M|7NvR-HF-%)ge{LG-E)Zg3h0*4$i4yJ~Z~+f(11HmQ6H0aa-AZK~1"
        "$badq!}z>bGhyJIP4%jlVyATv;a`yg$ppYV8sPn5>5GAo<CEQh!V0;Kq?5rWUL6XLY~I^%*YU~O9ue7#gYlrCW~0b9M*a!t$"
        "a3Vi5Q3l*Pzy{>)D$ZIygPHg$ZW~^l>e}VtP-N)1rynUER56{%$0{1U{En>I^!XXli4+@-7s_He^1rsjeigkZ?eaR!zh4Kz="
        "`-djriiF<r3nbYK=oe4NgQ^7^GtziC3P!*N&bE*fne`+brvJQw|!qq%Z(C=WFlwvEuwB<X0>wS){L4Vi^VEM!XjjQGc5VY^;"
        "TL&2GY5J^?V0T1_}P&l#R{^HpSt(%U|j`CCyOk1^?mOaz%m2DfD_WD5xKnNSEHA-rAYT7$^rEET_H+wJa`^axJ+f|*M9_aky"
        "M2%L(zIJ<QpP>WSv&Z0TUjTvDu4apoaw{pVtYz$Dsd8q26N>okozEvTuHV?M7w-!fdQcebf}$`@TT-{*v}?yZ6O;X6+ujlSB"
        "T*wD5kT<wWcn3iEmM$z0DPZ`c~lPZP%}4KNYQW{yJkA>@k!60y)rwoXapWk#14L7a}rCE0nnLTE~UwMU;)a}daJ5jKDT6=7F"
        "pq>V7w=IJdJwI61e4KAh|&z|HT)d>KDIwse0{9aa=hfK@&y|1sL%jT5`w)bK&GfrHir^Cm=`YGcm*i*_vX8=K$9P=@u+nJbt"
        "uQ@sK4Eo63AmJWi6pUPCekGPv32;5EA-IT*1!)u>l=b^+G|H-Uhvjf(uSfPC?wk@MS#N6$w}XOo6Nkw@S%K|m&vow{k=4AdQ"
        "VbbNlK!@{9zjjAP<{*ceC!H6^G#ga`>l58>6iw=^{Gt;13(|k6tgutbldElW5N3zjrH|&~|knnT9KQ`G1+Qo1P-OA<CcE9*}"
        "G#awR9+66l3#Nie%Hr{bivGEd!){gL0o8IbRbnBXc&2h)S<_%8s=)PixwdjD`{(Lsqw-x{mun@ixo;?!f23qStn_Ns5@$EvK"
        "@Se_bR6*59XszNT?^JP?^7Gb;Xa^!>+!p+IP(QP7F)uxph8g$zTFD)(eFqEu+EUv3EH)DS*&5569b43HZ_K5X0vVt>U1)0g("
        "-txpn+!FGoM-<;BcMVU=5v&jukRy`^0#_ltBQ#hO0$k4Y%15tVWfe!KHqeJ=Re+leB>Y_KmgNgS6B_`uM{SwfFRubyto~Pfc"
        "qNZLjg%K^)txH};VmO8ndk+&=erHqqF{G3yL}(ekCOI+_tX`FmteW|q8hX3+|y-OES#bq_!IK;ONQ)8OPw1!#FsXR5aPIyyU"
        "31rNkV$9$1LxN}WAYgt2dLB~Kut4%DqKy1u}_|kpB$)B-N8ueOgl!l6~ZmBaGsBlu!$w^sHpX}-As3@;Du54yQ<FQL8g$uO-"
        "MqGaDPQZ(9);s1d0kRI-NT-Ryxmv247&jbd;xzVHr>7@6Io{L3(YZ}x8VMc4a^!d}idJ-=ot_vaf_r{=e56`!q;9`v-3Y|2I"
        "k$JNZtG{i{JB=QR`lxNwY(v(iq(>7d9p_tPKZPtBXWxD+jnjl^8EbyQ@f`Wi=0QuD%I*`ofS_keiA1*yGWQQ7)q6Mn@$f$11"
        "goz^~K|#sXHlKypP7>3SV-(506d^;oscaRi)h0o4tbZnR{JiFQjlNCKo2=iI~3jjSn;>esnrkq``M25lkkMYIoaaVfE#gPYk"
        "@dc?-Z{Tjff{_8Y~C#rw&?&|(VmZ+-jQ`t`3rH4ZezA5^C;cSzAvNr@pep_X2r6xA3nOpmhG=&9AEJ-SdPosxGv^{72^tB6W"
        "%t)pz%rC&YU*KxIH8FDt_RsHV|)DE6%aV_RRtTRMSOWJ$0C)Z@A8PMbUrvBpp{CC>D64%w++ls~0IxHT`6_&>Hf#R8%B?HID"
        "2del3s#QwHaX{sLZ~wXS*%js2GdkHn(8<|}LIICv4Xl%D@`wDU;{Rs<x#J2%RCYPqH`r0Yr*XL*_}nq6#mh_vnWF)+=q?=Yk"
        "11ojY(a*?j_wi_EUyP*-C)qse2$9oRE5H!9b_z0G^*$|FZos=86*~|XxOw(R&!~stz>LGzgFkqMl)ulNHU@Y)+42=?!Ws$Ys"
        "s8`@~?la(88;4J@`b!PEQX$dRI@MKh;I)+<NY7TN&j&S=HMey*|9q!Z*>@){faPb$b<Suc8DD+Q^VVG#pgBOVZ$WxE-;aAuF"
        "{?Qx_Fk&!5*GkD{MOpyL1=YYy2wfG{Hmlh+Ur631=_4Kjub9B(j?9Hc(xC|L*HIxQS29Pyc<{6b@`t!DK2>1Wzl-?C}LfPd3"
        "5>~>A{^ywGMWD(bmYG^^dqhKJS{7OvoSxVcxSyk&N_W1DRViByMxVIp9ZB1q^1%l`=4b<z`Y}yx1ED}a6g-BA5j-7-N6f*`F"
        "%;mM|uVf0uBdkCC;rI3BlP}b2m#hM7HQ9J0O=n0>Kq!VM=WGas9bN8`AwG*43H(I)mAHMMHVKIrd@)c7<BiQABZm#Kfv>o51"
        "+CJf@`rHE|A+<?T3gR)?{Lp5W3#UDPIXo+YHe-B_&wLIui8WylfTuAs$H{uCT}tUwQ|MKrC7wTSUf9_YoTiWOp%aR$xPP9vr"
        "kSAbnC`-g~C3aofLHY-dzQ}0UaE^(XH#ZY`+W;bscu~4}bWP&Pye=8%-r+QJYvqbay-rSi2Wlhj<j_bf5C8E9ND)wAR|*T%&"
        "iW06JKUsqWmnqQdE^T_61KY}5e`qaVR6Il4bXuU1#HhIl~6hXaIRvS)!8q)WY4(`=e%D>0ke8ZE+>=r#KlZS3TgT+Nx9zuz;"
        "J$2B&W2v@|Xh&Nz%C6I|-K9{_~h5QS*IY~t00V~o#y{rJ}ut!0=QJVKD7~oKf%7;hm0<><ZUI$U>ilclU2`iO|YT=HlS}NPR"
        "9T`I9Q6d^sESWI!HYgVegU=6b1JvHHez&F7wVbM@ifL<kv2}|w&HVq*TYfWXQ-7>E;_hVRO#GV9rBVJ}UwH<iO9q0$M>8q+L"
        "Z<iFz(5f9h=5<?#l+g5#0<DY7}YbFiJco(F^M?C8+4yMmqRx2uBHmkytd~k=#q(u6k}Z@xa~6UKiCGbXwarXNoYeppE(SK1G"
        "ufY&4PzD!@i5*!V*Bqer~bVF(zkvKA={E!#rq~ICxq@_9p?x>L`~_>)#!}Rj=+$TbsU_i>?9aHQWKWlDMycgh1LSftVx4N>>"
        "D-S)V-UGhl;tX^y`1;B@?EX^T5zyw-NTJp0}rzSf8Fwn<^kynbsxwuUp6hIkUr)E=S>H+78D=TkMh12ra)_uXm^Y1>}vMp{d"
        "Pq-<*Y!z4`@$|+anIxOhb`Ag$Vfw1>`IC|u)W7BDmEYaZpyRqi#*33BoYD*%PR3?+amfOyZlY>|C20S(u84G*#_RWa_6~z3N"
        ")wEI>G$O~kapRiaxp&{riKD|4qrkj-@18CKen&fS)Ys~IPHSsS`MOkT*R+w%>vzBPT@zhBDIM#J=bzagdHUvw{_&swCrV_}d"
        "i>>6H9A$(jiXfw;{PxI*Z)Paa7+*1f23BgqP6v`b+-U|C;&zilAO6-ysDU3c&T#aI6=(X8c$pL^z*+nzSqa!c%)xH{;?XJvU"
        "=UViHdJ*ZEH4j>E)}pDikV;#xr(?yA`lDXRkj~B+P~O$mfsgfBW-4S1uFM{deyeVutqQ>8W2^n`;*5={nFc`S8OJty={L8Q)"
        "Vnb>00pdhqT$cKu$zc`7&jbpQcBnsZ~V<g>b+$ST$@tJ^7S<Z-Ljn`kf{D;4p{J9gX=rZb-sA+JuWExG>l_tJ}aB5DM6S|XW"
        "v&~%_|;>PV#EZ|kMPrrSjE8qOCI$5vEol|GpY%<nXKC3X6A^xBS6Ld^Q>JC8*sE%o+cuc1wgT;``ZITf9jbVY&ANDj0y3O7t"
        "fTDINq+}#vq<mVI+&q#DdfeE0fC>>T+>o}=6XWonBUXnk5>PN{1WB3iD+vhR*i3wn-=Y0O@L8Jenn^HIN*)jiNAa4E%kT3wf"
        "r`yYqGBzWOT}!TYp(5VTGzI=Ea)8-PHZADna`>*?CI6Po{>E9+R{YkVU<{fw9VvNf1zUGMBn`GH}(AGGaC=z*x9vYi5oVUOm"
        "ucpR1sfG`sLH9C5AWe+|}0BmMzdysi<H5`WH6s#FWR?t5=oJWF1r4O4%`w?GG&2q1R>V-7}iKj?Wtk?F2kiy$_&_9k#>Q#2D"
        "v}m|{GcaLBm*z6nj5FeQ+6IIK|AZ<P~>5Hb`jT%;_xUL?N+Nj6@siaGDl$hh#%m_mdD!tY?IV<huf!rF?ok3ko(lj6P;Jwb{"
        "f{bsXi`#macCa$akpJJKSw?oO=PSLnM9tkGxNTx6OeV!j*vu;uRHZpxQY;qU;oYzfd&)?Cy<nj1=)dX6r_J54bjh0)xX#+4^"
        "*F-eotP7aIE>N+6+z9NFkXh@)kxAhD>0H{b4S|Os0rE+bn9gRb?Lq(rbw;OYM(YD!n9FTiPH>l~%32s54?tgB3WNgM+1j>NA"
        "i|(HK|sXizzz5Urn7VX>NO){yBChE3BsU^j3bT0VV(%%D+pQ^vICPt3sNqx3Dkg=4SR(>hRsPR2nq^+(HRI?xE<ad#Bf?=6i"
        "+6F00*+)F#%OxyID{*JBG;NN9c8VEm>foBNPZI<n=qYKNux*$V|uPHJQw2Ou3&*41^9rNa6^J>?D%3DnNy-^)(%7GKBXBcQj"
        "yYlr>M=1+6_khnL5}z;oh0pBIlco(*iDaGg;kr*#_+hHNm0>j~P%b+c*T+1#dp5%R@SDiR9Yb>g+u8g;u5PQnv1ZYQ!0HUYV"
        "C+v9*7@i@p!;F4g8P$+1L;L_fR*ke{mv$?Gms`jO2n8hvA9zzxa%POq0hK^JOu@1pih8e8r44Yppu>;LN=psx*g0ewa=J)%w"
        "W&3@5PV8S29{v~izujwDoS_X%9Oij)ok`Xh2%?40swA`J001BWNkl<Z{p9(Y2zEMUJVzv15cXu9PT*z@(4TTN$$TEaT~}Tc*"
        "Nx(h$6PvN5Q}MN!cpS==y2aenu!&go10qA<-anfj(CH5_3LNqGdMHEH2@tpuknl7uM`NONZ1k({s#ym`x3bi&Jl_#ER-A`sI"
        "zXCE+5OY;I|XBW!%r_R`i2^@-^okSVHg69hgA1saaf3SgUg;R6!&|HkE7lj#*kv*ugO`eI-c{;eFbhOR78$Xd0WV)I3)rP6A"
        "315jDC1d^=(z@ys89-&)mtF|d8c_2(RA*p2JYeTYZn#;dY*>vtO(?xt033Gvt_Dk&^biRY~5zSsmi6Sl~F44i>0hAPY-)jH~"
        "qgav!;=JuAMUGTTL&%>#+p7DT$W>CB++dZYIv~_CoD1IxNL%xVsbKCa1xZWh=oHNVyz#Cq~ym5a>4EY_-JJ#I!ML}OY`-R0h"
        "l71#KEhhAa4lirAFn0-t_~85{;u#ylB6)+$3koMU0=gcvU!*Xb3|L1}DjBq*j5Q9>f><_ZJZqA6ElEH0AP-aE@S58oaKtZ{L"
        "U5#G_-n?s+4C#!o+}pfs{=p3iO!=>E6K3tlbK3Qtg?JsPes(~4dnXg|KuABKIx3+N=8FUg&l==+H*!gL>J5LRjuArZ$44ty)"
        "6xbXmk0^$1LcYC=B7+AJAw9`U2Fuu+d*eIw5$60zvs9`HrV%cj3W*4Z9Cbw0UD!a}QcO<`E*VD`3eJyNR1;{BqW**O`2xr~r"
        "aq+J7)12`Qc)JsMs{o$yihFfB8-N|wBh@0&>h|962Bw<FNqtkoUs3XfmjfLB307QJj$kF{g)lH~hXYT%){K-$3Xu_++G$E{J"
        "Tp+qEN&j$iNRca^^(ahsfz1LC0CaHXykLPlY7K$sNq%S7FX`l49du>g}=f~z_N5BH5Vo@WR(P+2SMh^#)^lWCqg#>}bj0N28"
        "wat%_P0!(jP8*(Z9FSZ)6CNb&kaW6{gFxd4a{9!s3mXL)4Xz2Bak+6ogO-VHBo?=}908HUg6bC%zL^!f7gjZq;4PC_7PeDKA"
        "|WwT-1v9{8(|Ly!d6vNiLlXmj^P+dpksJzrn8sH^m228YVf~#d=kXp_TuB3^RwShu6bKN-ZH2z6`0vf1Owid|BLIlTuaNueO"
        "V1JuK@=-&yWAl&kUU~a<bRF*378+66%-n;h4U3+y(Gd#eRz7g4bjyOCn~0gXhAv;l2_C;VAN4K>rxC=Cz^W27*Wnl7x?I27i"
        "r%#r*5Wj?X7Sli%k6xBVlxao9M->~No7@^$dL8#+FCi}6emU%)YfhB!>i#_Y7lwjOEM+`4tk+BXi@(rf#Id+SW6I_NhEy16Y"
        ";5HX>Mb&+Y}(N+)sra;1yO$-BtEJ1;X$$@T!a5)E-Dbz!dX1aAcQKQqcdj;}_n5owV>7IS+x5w=ayUrknNw_!%FTn!@$ZUf="
        "aP6GEz_nU>Epoj%n8vfAC2|~e&=4pd(wUScJ8+#6@uaop3E~Ln!gpdo2L26vGdPlFC{7~JWF|)HBtDm(k<Pu~5<5!yOVe*>Y"
        "8Xxuye%iFf!u;z6P!ReC<s7&oT*Q*lT2JX2Jn6MFgi}?Wi9uC=@6olf0?v_OmJO!<9cu{mq`Zqi54_*)AlbOnMifu^*NwGXP"
        "AkEW^M?MV=~Nivr|m*zv9uPJwEpnnHn4bmIVTc!m#HY)Rt6+f*K+1gBhr`6`jX-G~L3ND*tZd#}S-Cn)x3~|5%bm6zy%lBi8"
        "E;YE<uP&>=QW9r+JWz(KogHVLGfK@{$lGYny`0I_el$qZsK$klUP0k}8ZH)4+2KQSZ&7mf*62A<|~CG$}yG4nfd?l%dU<A=+"
        "k?eIuPg4O4En+9yk{kIb`)+qbRG!EUU7c3JpmpX0EJ-QJsOU4|dd*X`ALF%WD6iGDV*XBB|2Hi`YM5pL>G#s56x4id`zo=tG"
        "?|7b0?LPUVQTu&cFAL}O;!<HTkr>ChNCFA(%^Xu`^*U4D=(-KsHAQh~h(+Z`d>hc?@*=a3;c;8c^*EiHrEf6FKZ#hU=EMk|7"
        "thu40S?%GSURmN--vBIhh@<~0febJZRVw=ol|JJY|W8-@cVQ{5VuZcau&Z(--pLNnvonj9Ccy{ju10)2DqSMR27Jg>`%Yt0{"
        "kD^lq6{UKd1>FpJQ3JU{ZJHk$a9UMnGN{TAyC^+Z2rKA1DNKL(KU|XODeH!pPqK3Wfa_|MP#dpi*ZF2C^Pc2JXjrgqt}5l*)"
        "Qy`Y=G=SQ#M2K$69S4%$`Ynb1G9k!x<a+oLHHA+xz5H{4+CnMVDdT;^})F^@Bdz@3RhR%KBj4#+sM*=)ESM2i>Bg67boy=eR"
        "cQmacy8I2PTFcvhGHE^m;7jY;~9aVQe(#Pi`-)D-1pw34~*8JT91cle{Mu%r^glhr@2MA<AzHfe4GXfX>e|X+WD+m@2s8F3C"
        "NaoBKG7<ptdX!#WH8L@1MARQuXztOhGm&Q^MM6IH#|`7i@n)vM{(y}xo6U#|CFY=Q05&BD6mLeXMX+@41V)FH?gR|}ttDU_V"
        "i3tOj5eDR=(J92j*m-JkWI)N-(T7jS*3Rg&!3%NST)HZO3<{V?b0`oKV_|0qI{VM@qBD^VCu{D9XM@bHXVP@LCRsm&k+3U89"
        "CUgjQAeE!y(3V;jsvg91c!$PEc`z>Jq`^XVy-++{8{Y<Q(kF=gK--S|HhgM;m`m_)LiQ{idC?OvsjK>hk|A+ZoFW*%H}HBWK"
        "#D&VlJ%$0Y*mBu@B}MvVu?-z=+ecrZK<CWf8E@$#S`TzGsosIvSXh@TzAsIS{F9VC9LR|n-CkKm*+v=IGD-JR#pb9It+Cm~o"
        "~Hzzr8CgI@oT;JR=#diW1>x<trWBJPiiF;srg43zpCkG*R?jL*66F@QCk#!)6B57nDJ2qDiQeg>|O(C1hiz9f-o+EP4oP&)("
        "@0c5-cSn^Dir|Qw+Pb#Zmt(5Ub4PfX_(X79%1YQh;3Q^R@$!FCY}i_NaUjkN33HNZpF9DiABa;F2U9~#k%<8bT_UC=pLXr-H"
        "9PAV1QsOM2{TUOz|Wn*kma>;5>!y?-|S7tA9b1V8}b`-1drK49OPU8;tPlb)4#@jrL||TivyKJj{iroywJsY$pX6BIg#949>"
        "PnMf&aB!i(JQL@nA95=O~n8ZNxQq+U=L|;_`XgAvhUY{34NoheUE?k3&KqPS`{oEkQGprtouU>UIdTwkRmEUZQn78IJ6LB0l"
        "haPzjzR&)udnY5DcqR<Jo%RhLpXZiJbgBx$)XLq5Mko`6PuhHNg^nLA){)0U#k<rL+#CcQjorudw5%|XN6%B1KhI0eRU?~`Q"
        "`_En*Exrg9<nun<GGHy;TlPcqe`pgo_iN~PJPPfJnKUnCPIb2}d3!Jm2M>f{tw-Pd*GgI2wPvPEymD>`5ch;gwlH0Z73?4H4"
        "#x=e)cXyH+&^o`xY@2xX`yJU8uVX#8JUbzk&j3R}w^?6iAx3`acBs=l7o<7NjNTC)Hxw542nfpav4RGsjGZFbk~OB(*{euTc"
        "uZ2q`QHvTh#?Zk@E#P{Bkvr9m7%)HSMg=JHkWIed$CN6xfaXUgNQs%V0K2@+6K*aJco^{&}tZ(Mhvsqfn}Wehmw3T-3Ud=x$"
        "kyOQ1K_Gadg|ciKB(fUN1QZ+I)zPBKU024X*ag86qQ3LU0`oPISj6qq*Hj)(8KW0+D^q;}Zx0F32~K@i5Wh%a*y<g$br1FcW"
        "!ZE_s;Dvx3b@DE^<e-s?xQGt2hd;k}RandOVDVinnBH@l~MMl%wm3+O=)7lIrh>5m!cNq>@F1wp!VFS@5W^u;piZFuh^E`Dp"
        "DldKsi(bdJujEp$vJKwkM+H3LPSHcS<)k=)R;v5_foOrrg(uG4IK>&u=h$Ogyh(?X)10;QXf@VQk7{WKy+4*}lv0SO3;Da7_"
        "G6v6AkQGLLb$W8d%w&;?k(ER-f?jeKXf;AWNfn5Iga;i6cE(`cW{QxEjMuaHWC5Nb@jj3Y3O^JCH125CVpibDzZF1=XD4}|U"
        "Gngmx@b^&WBfki<!(TWnPo~-ClMz0(g~YolD0(oAd|JkCT4RRTXf-o{m7<Z^+HV?TsS<H^I3BRR}nisdnYHLmZ}^z)vRc6D0"
        "o(DwR8~e7GDyFUTVp#0igdGbcq&2e~xJ>rt)xx5EQH-XY>Goi8rK}_%{<KI0FFLg_0XVM%3X}^398rq#C(VOO8qd4$mEzw=@"
        "a7I5?FOM7*B)fX{=<Lu(3VB$CzC8nse%*LZza6Du)`Az&PdTPh7^3&TPt@oUSOFX>t4+<E`2wsMe(v0^?o>g?K#daFH~0cTd"
        "euiX54AiNUE6l&Nuf~Emuj)h`!m67^*0>_85VZs#^0Y2Y@AO)jv)uk|Q3}o=xW1G&PCh>B-vQW67HcM$Kj;1(>jb*ZFOT;rl"
        "#Sec*@XKd<JC*0>*To*7tsW7epL<Fq-ARJ0<iFXA{C8Llk)aJT{_x(wtT42(rX{xwswCp6i`shRfsk6$nT*sbqEUhtf35^p>"
        "<@+?z{$`?)9-TraXJKDj?@-Vo&YG7Mnz*KJPK=-g-;5p865b0Ep9E@mNYFAuS`&p7E5+e@xYkro($)<^k9r>VYFu@5F8lTB`"
        "qQL_?ps?IM3p-jj*YZ3@hkMrEN5ag2bzBwB^{V!qhPgq+r?4TbK-liOjEow{z8ndnl|Fd%$W6^1?6an3Ba%dG`T3+n_<I=NS"
        ";cMmHK<a4|JRx!J!|#uh;(pZ-=v@<}+!LJ{Ixh6e}~z3u5t{oV$2t~B2-em-%C1eWm8(bjd*XH_(*%ukt~kCK5|oJ!_;X(?J"
        "+v~?sLPO?V#V!`N(Wl?aU3z7DOUc}d{g%VdPYS~Ijl?8$a9Mgck0^LJ!Z%pqgsbe4kp=HGF!Fc8TnS|$sFRz5t5pf%d)8u)_"
        "G9d4To|8Wyn7MbdykBCY$<YM9FtN7u(knsQ$MTOPCnUID6`HG^yE0}{8O9;<hBFh4T!Nrc{>U+A-W~8Hfae5;PJy$06!^24W"
        "UoZO?LYFQhjRjbi7L@l$WTsjg#`4Ny$}$$R`XKrWC97^n(L(U*zZG@7`2`1fpDyeSjH^l=l$b-t7<+IynKeLtxg8+2@wMc9%"
        "xh0U?2ML5|EHMpns4MHjTAsOH-6dp~p%W3RZy5oh9NMk@^b8wBFcw3g_I&roE})Is~uUmy+~y-vfy@YoCr&Er%Zykh@tj<@P"
        "1C=g?KKht)Ps0HXK6POV^IEO8(K&iTi^GH8SPgVxKI)@t6W;_r|q??7<QWglZR*&u%&1kyg?yjc+tdqt7wK_`qNlLAxSgN~w"
        "zs?(avc3w*4vhW8=2C=sh6EQqf!_t+WIV6f$O9^pgqt@+8l4e}(+Tw6<C==nL_yHLwi!R1{k35BQh&!$Uqvj%kwDabgLU7ED"
        "w=k%lDPqN7M;UVtT39?(HleZ}HvowxZ0<cv%qiJ<z$aE`=?=Ps2_t_gp$9>aSfBNoD_i62b#uRFjvNrrkW5aKi5(0W3#ROn5"
        ";T2tGw~Ynu<jjj;JBc%K*3%29%SswI`zI@Nh96`gTXa(098tc!zhze8<r`ZaldB>hY%gJ<Q%>fS+Nk%5hq0@+aQo!!MGjs_7"
        "BrO^SP#&SQi<1Wy>B-bMH7SfTIxMfy;vUc0r3KsMfIoF_sjO6^sT##ooU03Qn<D74tFwjUnZ;HL(?7fZ)4QR<(kS-b=<lCFD"
        "&10IEZWrAn0465L>V>)D+e(^QgciE?O{nhx{|0Ofxd@D3{n;sgWeN@768MI~j=+*K{{v!VCbS}?D-@V2HfTT93JtySIiAl3J"
        "$JAD3RlUZf1dZtTrN&xXBd8Qqu>Kcy+)2z@NFcR-LBw=yMzC}Uek}yoL`&n^=7=BKzRF`pr2^&Yj>A~?ZeFud|Xh2yT+A;B1"
        "+Qyr)-Ur+XL7WFtI6F7wtXW3Y0v&rdmZC=If0W0`*w)fWP31B{tIVgT!e<p$0CL5&gvOI<i@1~FX9`GQO7C^ldi3Ah2<r&mO"
        "ab<0rqOb>!o}#0qmOG)V8(u0E>*Dxy1;qxwhIF`yw)q=jJ)#&6#)nvveO99LhXa4@Ie?wFlR~<aawW;DN7f!3Z7Lt**L_3XQ"
        "6!**pDo22hkPy{gJhEO#+sO)m@;dv@u8~qNc2PgN`l6IM|zE<yF_UcDqF8jbYdC3J2?z<#3(3Kh8_&U^sxZrBw-3+_<&~fjn"
        "|Zv?vMeM7`h!J`4`SiZuHXcSeu_@ha~_MSy<;9~sjsn>rqf=M&mAuSk$sfDv*$tsIi3#AtUpt3J?*jWCq%pvdmIGA7XV`>IY"
        "lMrs2D0|IfJJ8MNpBN5eeiW7-rTrpX=e=0`cIN2v){%HLq=rC+#hY19!jPYw>WsM{Ns*AAwrWWbMTVAXc3Hl6Oh~T+~5D7_2"
        "MF|#sukqjN0HHg{WarGQV<9gfLm|i*g&h>09u+mPc63+3BC_Xjvf_9P_DWdgCH9Lc2!pVfHFTv9uv`Slt~Kfb38$5s1>9_!U"
        "BaKK0}?`N0>|tCR@oxXu%zygjicg5vLwGYH<aC&9*k}XE<DK~p=I9*$2Og+W$Js^ZADlyXCGqEmeH|vG5yTYp%YNa=)9=|!m"
        "}Yg2#Pj*IIT9$(_%5P@u;u!g3^L2VKL4C2?CuCD)&Wi&(e;U4I)T&TjG1%J0J4Fw3S(FDoIMPoWceB&H-l<7@NIZLQstTbLE"
        ")T3SCtyfshB2C=OMLWshXi41alN1wv~n`b3F$mKNbG&xh&;aNPvg#6!dyB!_BqV`F)C8oJm>F$H~XVkVwLk-@&XcPr#`I5S{"
        "s!7MJ|LGwXKFTg?PLJWkzU1=W-yF(>vx^F%+Cxhk2iUngF8D18ygNMw)MW%%)j}Ka6tjOLY8=KQQKsY;)-{DQuv5dvmQ7?fq"
        "Z4zXd93&s9rTpjyA;~;;#7B&2B`lXCOT@t%klA{<nFDzrSY$mb;&8~3ExbiZHOX;r+^{<o4kSSkk+Mg=8@(2XCel*@KbH!oy"
        "kg<l3Fjj7Da3WcTNOw~xHh6|8&U<+gb}0fRDv>T>d`jtbZjwMS)vHVPr{ZM>=c=3T)`QRZMlw!sUPX6As}D$+hWiQI3XXS*D"
        "QXBrBby5oL7)Nf#ra#PS=D%CsUa@zCam{Ho0S*qyd?6V6(UQJToMS0FOf(G{$MvLG>z=8(t2eXVLHt@g>YmkX5>Yr^lX=>;^"
        "4}Fe}5232zXLT@!G#dC4&0YEoN5Kp1bq$!N;Zd9W1#Ra6xOh65Y2W2QXg3_<>Uz6U+<bvbCC`{TJdR>sTX{LORo=L)`NrU|0"
        "qkV705z&m{Ip=PCGUxpq6?aJ_dyxboKpsc5_m2;VSS)Vn<K~w1<x@g?Njpji;iUzy~0|}7BqGkY2f!FJ7vDX2n>skrAp%ZaT"
        "pjQW}iujobTee~AkbOuiO;NXkDqib+Y3u_xbX+SA#-EqkkU>UG6-w3P09yzXJNpSzT1owk-I0;4Pvq3Rg~47Rz~YNwG7<H1K"
        "CO^M+^aOPDCY*J&v`e?P_3XPmQ35CKXM0y4Z`@M#vlU@@iKHVMN5*bfUzPdhQK(`Go|d$@PpbFTn|w(b?gXmgt%--B!;BeT!"
        "xZs0psNBKtSfWL=8IxxWEu&7Y6ad_%RtPyq;H^)GlI>30^sI8F~;HR&+xART$XvTH#R$JOk{N95ft+m5Q!cElLzdqFM>rtvN"
        ")&x)((%s?Z4Pp#!<L4LXoRuQ-SM0ZAGDge^=avBQdN7}&Ae*jlcyHyCJddUYRCYIkZ1xS3u@QxZ9|HGx{xF}l&TrL(>#y?PS"
        "_N^@UV)>+lGcw7m^d@|-hYk-BbMAe(&5LFyVVuLnY81(Wza9vIf;lo;vUt*G;V9U?Fs~j)_8W9vGGLO0jrhewX$H0nLg?yi="
        "wH9y)lDv_$;p-Sg$wvJ-^Cif{%wZI2sW08ByPphN?wgI}G6X{jmx2l)Haf@XUk2(TRG;`m)mKmhTF^{e;)gJ=RMSYb!1T!|`"
        "tLIxid-N?616}#OX<Th`JRcVER&4dsEhxci0F7TcKlTc`2hP1Bm+LU$eKzWll2MV!eWVt#pWrSN`b<8Jay*`Mo5#>TkF7x!m"
        "65MxJg$0`grya9z9g|3;Tf0pRC3XPe}tYN_ya-;EhC;gvg5@N=Aa=IJcqhm)&-G8<@4?`WFiV90=QC0Py{;+9c;bs7?cMl5f"
        "G6&=OBLt%Um*_id>p3MfmPO~=yaY_wa>&qiXlS>7i)+?$f!4OM*)R7r-Z@^bBT#z^L{ACWbkJs?;Si^aWbLE%MwnCp#oJ9hz"
        "$AtCz*MG0q}&K&nV9uE|dkz$Z=#<_SIXH`Y!;+j!lrYK;oeyohu63#DhFm7Bi-rx^B(hm+T6^upP=JBP3Ucn#mp~_&XBxp3A"
        "2a^zC9M7OqX7T~ao2epC<@l;LKqg4}p5O#b1=BYP6a>vU9BXxL6)6k22p}<_BM9jUz(jCB(K(ZdE?`bblVG1m$!+bLg`s1&1"
        "g%9jk7E+RF|fI`QLy!^0K0^d1o#+@*j3}s%jZ0t>C7^0Hp=9ih-H&0Z5Y;UyqMZpf!#vCi_$&UQ>|At1p{aqz9rc3`5Y=!WI"
        "?W@M@Hb;hQ`$kNsASuGM>jwc8b~CgI#bX3LIp%Dc!nAF?MUM0EHHAOp~g#rpY&HE%T-IBH#<8f)sElb9N&q1IqaLbY}Aje*<"
        "z%DH>rztD>nuVxa)o4OUJ8nBx~r2OOFTZCI7%bCPk1MKKIu7?UpQtb15VUP#&1%CAp4on%WfH?9P-3bID%Z4v~e9Ah<ST5ln"
        "#4&H~oD=of+Qz7tv1g5+{zsDL&r9c%>c)Pr;%;#ZD*k2f42gke6GY&!3+~A9;9R`5IN)tb?S0H>Hs}j-cj)k!)WXe`6`4Gv)"
        "<*A;N5&~gcLOcumixyi}2Rlp@q^Ll~FM#ew0SgsHAq*Hem`?mW$oXTuJW%In1Z>NMPnr?vGC(pH%D^#Jv?;j0WO8HaBpRtPs"
        "dF%C#M-fr+#CCt{Uu`P$*%!oY7J>^MAZlq2XqBh(V&$}#yEE;j?pJEfk~V7b2U|%vs~z!q>Jo!6-UsQNH17>0s?`-fj>+^8H"
        "<=z&&T+u6XZG$ZzB~0_@MMWsAAE209>ysiW9L?;qj{PNI_7y-O+3LQUFKx97uL)?~ZXep18Pk_Sdnt1bZZSI5f^F*TRIZ#to"
        "1=2-+BMG0OLG_LvUbBy2<9BCxBnnIwr3a5|VP4+JEW#JN%{m`Y#Ll4<|FFjx?-koAEQW4_XUS3t1<s85x`E5%`u<1`XLAJ~5"
        "@P233+8?<amSeEmREuxNv!49huprB+f!dfcQ{5x!ShwHXlCk091yiaFQOH3JvA$X&D*U>dSIC!jpN=z!OCz3`>+Qkct$#!{y"
        "EnHe4`-YPT765-Gi7xFvC4%A>qskfLh}W7JXHQdgVUJ^1*@CpXsW|o~Qzevqg;jd_Lx_x3as0J{6IOCmCFj7=A(;kiD$tBqM"
        "u66+svD1LDqQD}U`>^0<eR2JOD%3I*pmso(ME+Uj%NjN@)Sv@rR6d)wKmxU%vwR!vRcqa1Dw9FRKc5FKBzOc3BOB0g#DeE+i"
        "=<Ud&BQ-QfAA6B_b&W_(r!{NhbL*0fu9N`Ty0zyCT>DZ+)ReK#>DXM9kt^mzCY#H7u9OTM_cwYEnZlB)cf$XhJuelfR`(iDQ"
        "cs;Bb$th4$HE3eGhw1UN*>@r2+aeXxl=BWC^pSIqe%VTHzLd#9@RgP6E+hl0-BlXVIrVdBbj4+d?DxuW}fRlk$ME3%JQ$bsO"
        "~8LDAHfIOgH!Ltthv+f<<MLIUfcroBKqfmhEu~$IB)lpRh#zB{2e|P)dZ=gyv8ZimJu(jeM0=aB3tV1%svdI7OfBvr<GKP?!"
        "g$Pd>Km4?Eq&`)Kq2$Jeg9(6vI6-7J2%@|o!1R-6f{2nb<;4Pn$zYMmfEDR;U;@XrT0*Z87)k;M7{Hmd3tBPS9!wo+ohb8pp"
        "y7u1*Om>3nFUtR5KI__edrLw6h`Esf#Ttvo?YF8O1Vy202rOHUCIF?D-AQJ@N>CV<c*dpr$jA<@fM~TQX8N8pzW3_qEaxl;e"
        "4v#)tz-j*dcn^unOa>tJS*7_K3J*IG#Ruq$-vI0JVO+YR2yiSRI4pF=fLkgrj6&9xR5}sgkNn-%jI!=a3;$P2Dq3zMaVA1&-"
        "u2Ql97M?#Nls_^%`OL8T4?J)SE83!e-B9Kd4@4FuU^XxwNmJ1EvO2Ldh1!D5)F%$?4N8U=nHRc62`2B72+=pO>}`F>cHQ2U9"
        "DSl2qWA@m6v&(Gga;Djxo5P;A1hrrM<U{NLs7EWM!cQQP0fz<<WbJ%8c8V%3Dd2iMZ2hZmM#tNrd3H-t@t%s^z3s;fgJS3C0"
        "y}fO@Y$3olY;+w2Zw~BSD+ml*M4@BUb<w^RHpM6JWE>LFd(bLh0Qntw?=3vW#<>nXcQy%B2V-bOdXi|`-9J#$f#VkXi_Zywu"
        "A$@RdHMP~_nTAVIQ5Bx-vMa{m>e7`g8&32!3e!76KZk#L@2?XzQ@_8tIY&c&;}t>SA`8DJe=Cy)wQ3MLRrr@o=6FEA(RhJbB"
        "_7~unG3U%&Sfr+O&S3o@{xG->}8y001BWNkl<Z#1ls@%>ypCa$bEQd1PW15dPNIR!|{u`W7f1SQmcAzU2M67GIOxedP=X{IB"
        "c}Lj!74Ifjx-L0CcJOO>?^iKYil!j}ZtFC_?TpWO4{#}l0J_dNgucSmSU!r{MvPpJZyF&?)^j~?l>RGA4XOkBUdC#_cJ*$S&"
        "WOkwjC4#}{lvdcj=gV$-Ax7Qaax>hf14OxrO-i9rET7NLRhgC+nqr%sznh0i0_v!cLEm3b}Y4Sbkm^hK)Dv<ZU(m~qbM^hpb"
        "jT1CLJ2qR1#g#U*rcwi3B>UQ{5STg6*v#=$>LBE#{L*R>AkIXugOUZwuPU%1XPA6kSi$$dRSAsYAA_|GhI@n_2!<xK$AW6KD"
        "t{<61eI18e(SY8Ldg3qNwCSjW$=i<_x5%rz^*f)p%JQAj@g(mMz)AdEJ@Htw`$IGDtI}nVCd`mG%I#GY>9`oGHRVgqLz$iy{"
        "PVGXBU7Ek4FG;5IHXA72ifBKeD!wB#wrHuVBjvJk!avC%#-`9O@l!iF<t#oR}vr_yQOUI7`qXaZh23FI+eNRzNiOY2I)R*$+"
        "@LK{qoR4@swV7N?`JU0vO%rMka&D7hnoX^J2Gen@A6-;%w;H^D0zcdce&?Fo`72#_Aib@~7Tc1CN%e$alTaD_c#SPqFauhas"
        "c0LDS!shEW+bTF!{OBBhxiM3nk3o~q(({+a!U?p7G>94=u-$1Cw4+i6r-P~QPVpFMCM8=9yxotEwaagJrEl)-+ZLMIGI+3>J"
        "%#Gsvw;$vH1WY8bihK2hDIBD7LWe<ChN1ZG`)@Usf@DfKU8g`G1-WZk^Z?!xnTZtCrAZ)tjmn|4o5<SCt=H~KTZ%8lm5GMo<"
        "YGhfddl`ZQ24vJR}KWukxaWcoLIh8RG@&t#R%;0?m78gqah>BrcMVqGSuxM#pU6lQqS*;vx)L*CS|o+RR@Ug!Ljx5@dE`-i}"
        "l<mO(?OF*`!hemVfitA8f0>WBdCD)@n4ZoG+*yi8CYO=bG3++y?<1W5ms7Q$a1v{rN)LF%lcoedFv2EFt-1T$~CgU!k$%pf_"
        "803Z|6_EhE<L!>GNGNU{LjX~&Der2P8zD>*3Euia@n<|;7$1a(&zSHcURZXZr8asc?sz&Ey7XszMy;wv<=VOs}G50Vvyd|ra"
        "*JTu;h=|sNR7veOV`J@bAj63s8*lSS9z=_2Ba_@in%U|v{H|xf0xSo&-fc?b#^IjO>V!2?|T1jh5Wf+Hs;bRTir(}Cf-jQ*g"
        "pI=H~dw1tR1{|KWo!z?S3R&?iai6f=vv*;1R=a<*(f-5u(CX$ocz!(pgS~xKfvJMAC%Jd-w_L6&fP4S`y{?yQ<9gn_`RP8We"
        "){yOFcs4Ua#9Wb9uq|Xs1<m`+!%5Xe4U=2YBZhqW?gvBw^!FzOy_Mh7zNL$uWLSfc%=8>cX0TeL!O6*Mpm?0)7lfIYRQ&!T1"
        "!k~xdVk~N&!xPWYh6f>!hE>sIGe@ihZg{D4b-<?A_^meGi+!J+MbF&o3;W$*Zy?4BprW0eBtHkBK$fBtRtKU}Bx9L|)(AcyN"
        "`=S#5hu>v(#8ru$-lJbL_C?C%gjB9}sy5*aak4M_oCYV8pOMB?J{dj8~T@c!W0d=i*_jjf@A&oky3@k~$7PxbR=yJ4Sx`dqj"
        "wCh5dUR?16{7ob1a$a8!C^b>FYPJQ~f-*rdqfvyLYOtvFC289WM0{g7nMp|xaPhUQ^`gT?4_b#XqgaH`Wb$fH8wXT-R_bt0H"
        "xFUFkpAJXHwXnx{Ep1HROG#fMA);Z<{rUO1Cd|S;h0`Y%8VqnUw67k?=KS>LXWQRDv|OI&=gyBm@YnIa!+u}?hO=yEdrzOuG"
        "hp9f3m9&>xVo}~!#&FvbJ9U1S!5!c_273obF`4oPCkg|5~-kOvm<R~^o{TCn&N`v9I|gAiSGA1c5{1SPoF)qPoF=wMyG3Sv{"
        "9E%E8z+Q1PTLTVbLSSziA?qK@h5J(S&>v0{8f!#e6M4z!&m??2E14ZS7;cJgO1cQzqxB(y<TZco{5<(MHP(!hm1lOz!OL`F@"
        "{Fb;jVu<KNIT5%{tH`NP@1xxKV>0UpDuDpB|t`2lQNxuW41s=L@rFyOoU?wijqFZ8|ypC8_yStjYgcJ>vv@4?ZLRVpRj9|_>"
        "q&9!6!U%YrBJKSvEsZ#5OkCY9@6Fqm%IJ8Vuhc!_yT&53}6mouMAXcU0!M$NGTq+KU#F%V#zLb}JB#_~(fRE<Az_W#|PAauj"
        "*U<CKrL(rZwd?Xr@TU&Owq4({%gak^H`<m%wz1c<XV0I@k6_b8P@K)$?*5Kl-kgiEpZEd0oe?G!ESYzFSZntco>as2NZXXE9"
        "?96n`He7S#1-hh^2}*<gS|!SYyV(Z@6BhQoSbMnoPU#e6Gwy)n~>%s^7`411_;<FEEE$a8oSO?4o`^a5s-JTSg_hwP0qjBX)"
        "EK@!CXY_?gm}OxE=~d6&7YRABmoEHr(K-H`3uI<KjW^K#q?;XmN<-`Chp~W<uuaZ5DvCPzF%3VR1NAJ3HGleCXO;UENwf1Ce"
        "1`H;3a3Gh!BzLxCY-F+ztOPEfJQIfz?(yLNtgrHl_F&St_eu#qTl!_>{gr!t4ZR!d;&*cr%0yS<?{inzj-3tc~fELqHWHd0`"
        "#vG!oP5pq>wcSZw^HK)^z<ubwIcsFJyXq(V_RPXwuv2Qja_rp{kQ9C8it?iO%K|;(~SPkKCUdugUl-PifFhZ`URveY6`BLKQ"
        "RO!f&s#|rhs6`?gCb((bS-n!Wg9nGI*4?%4JnKY826EBK%=UK=Y(e{L^6Q|0ve<xU%ymJXP*)iUm6!l)ffgaod}n7z&u1_iY"
        "Gdvl9O!y^MmW8v&!6dFK%9!x;`@A2xkyEzVj1bsg%w=hD;!#2^Yb&O<G?vYb$D<*RA$CAK9fm3ADAHcXD!K+2{Osve|huHGM"
        "R#cvhm2pXD=^qb@=uVw$wU+WuCS(0Se>&`#ZbRc6<NJTPs$|%C_OmA&Vw3qB?=o$R~0N2557@T?Du|#6)r?dtC&`6Sh^aON*"
        "7!dek5!`b!HJ`K4G)j;&Iw>R!8pzGX86Uu79B+Blp|oGH(P*Qm0$T1z!z8Bh^OI9+^qUa`TMz=ucs00$`UG+}1I)i@G4lZmO"
        "Ni9^F4KprdSblcXM+}hfaAT-3R&1Tzry`h!MC99X~w%E)pmW_#>8+*VXT7Ed)ZpTN~`EPwu(x=h@;5Mj+XOdaFyJ}L9*3Z>u"
        "Qf1l+db7Ely+1jYVdt7L^i=fu969!6%pN@0*L~uMIV;s5fJIdR157}%Rjp~gNRAlDz;SXd$V@SigMH(f0-xYDr3yh)+YTQdh"
        "_g@=>fxjr)oBHN(00tMTCRyJ4CsUc_r6!)008s(>=AKt2_pl}%dt5~urV1_uB9b?#2Ld$vv;Wiaz?mjNO%>X&A?8&9cBHL<P"
        "0ZPDb{4CNBw~+?qSlW)~xs?eF~N{!|x$%{p{H@z3!WT{<BpIRHdm#%v8~6cRI3#1Z2a}M4!QXg}iCd33)fgD{UkQw~ZTBBhV"
        "&BifVg*TkEsEyCvrju_|pM&IidXfgXB>1R-F@e)#T3P)}AV*X`!IZEftQC1jJFSd?khoQ)?gZH9Eu!QqabUS8N>G`DJfS73I"
        "WIF)zqmFsIY8u9^D;0a*pRH&K=a9qO^O!YY~mZz%LEI|4c+L0wIl=9YSHx!6(@9anxkO^ZCbWCjTw^vO)AGHmGp&DAByf;3y"
        "7!ps9Jjq2%F|3*bUzjXL3R*(i5XU!z6LtC@&JbsxK#R2?u)-E!TwI7Wdw=JV&Shv<y#kz){o~94TNn-p+M}qm2zt@)1OWb|U"
        "EQ^<kT1!ms~sLx;K7x#kFj%*A<HiX1h2eKM99&IbdKS=R7WD=YBQ;TSem%t@w3O$&;;+txdr;92~M>#0p&-mR@oL8A7t0~0z"
        "M}sL?;&M_XoDSyQBRnC5W_lg7DMT?P5UQ9pE5?O09S8!0;klx24x(&%#)OgzEf^>Mzr;G25wcd8Z64b~<g-@ldw%`IE=iXg7"
        "8K(z&$uPN(0|^)jUyi#m6l?}3d)p4O5Zwd#sREk2p&9O6)<B~o!~cU#sU4HTr6s%5nrxfpHoLc!L{i2f~y+3Q(8$M+ELgr8$"
        "$oz}{#)r2w*j0IDTg8>Ta-rB@Kf+zAy0R8=_^#@%65(RW#`S`hS#<)a&*>ED;Yz>5?D3>uRBW)^vhS3?1X}3}}LM|oXFbYcZ"
        "VQWf^)tU^AsRT+eK(K|Z4E$sSU`Gdsat_UA%NA2pM#v;f*k($l^Ae`j^<|ulk^q*95Q5$Wmwcb9CfCJgM;e9)+iVZ4P}-71;"
        "q!1tlwL*DxmYR#<XTxrj4Kl&iBwD#J?;hUM!m+Gc`2X6!uzs@4s4HEqtUa&L$8{V0fki<HX0SOMzd=ZO763n<q8FxpgT8R+f"
        "F^N4Ge~$Qm?9l*d26LF+^I1fQ&V-6w3FM9o!#Ijn5L}f3IiFCQbtWA}9Nk!w3$qO2>()6)R4SL9obsRH^}^{n(vKSmh&NQyW"
        "nHR7}gnY~1ZTr_mgeShL;TU-`JkWA-S9nTi*{YOmO_SGoUAr)84`z+F!O^xgsCs?!LhL=5`NFYhdw$XY&M(zBXQSnIKjA9{i"
        "9-oVm{h$MAbCjvBhmmm-vL2MdKo044;X!Cu6vyq``4fLE!ToW2|osL~x_S9Y6+Rm#|LkEFO4>}JR*qL7B-vn;GLD%`5G?wld"
        "LBO{8T+#NA4(;ON%G*_Q$JZ#k9*?Zi7})-H*`~db_8QNO^-(KxL^aY0G;u5vUC*W*AiQ3wRmDDYc5<APPYrU`s+F4dX16<3a"
        "8fKl%fac0dK-G=WT4<YI=!|Ps+=DudsKTW;E=<h6HF7NuxD6L91%vBeavf>9anedPza!a1fbTSKth-|PiQcV+V^>{q*0{-m`"
        "f0j%^{!^xI6&{%qMrLSmA)nrK&1AP~*t9=$wtzt_J_gBqD2}mZYKAxv)wN+~Cmi#jMtkRt;QdUikuU5N7+Zf~@822(+jaQCZ"
        "|UfJ+ho-i#ms%*;yX8>I~;j%g-L7gntoq#w%9xCWjt4n0hOuqmpzkPO7V^T7M_JyZw=J*Z5;=6Xw8M6dz$03ufn@?_H57q@p"
        "*b_q5r!gOH+l2qzTMfm^%OmKdpElFkU`u0Xus#Xi^q)BFqHYJ|{-j3=i8o2D&dbK9NIG@Kep~^t@7dsCRq_=+@T0@b**B~v0"
        "hws1tU}@y!_8(ZkH?={Z3Pwh2!24l~6{w`+n!qcSIm=m9juz{f2A{y}sp2Eb2e8oW0msrIm`?JC8UlNIGGt2HbjDzS_m-3o-"
        "6)8WvV`NN_#OoXhej}f#+2?_#RY<;+eRnAJvpwBDL(cfNm`>ZvO><UE2L&22pJ5(Ntu;OIT33UtO73yD>=T;9Q!sHj;&nIX<"
        "v9}!~LnZ2v?TNP!RB71Uo^YfcGI5VE@6%N0O?_bUvf!%$kTiH<huUemb+={i@EVTCzY$Xj78Zm&$$(s93bdvT4<-pF!*-*g0"
        "4k!r>a$gx|m6e9mS{3=fa?bzZ5EaSg1c-d|IhNgMWQSr%1EN1Xs-bdnmlQFl;vn0sYQ5Ej&2kn;+LO{%rBZSB?+aB?14gU~;"
        "PQ`7{pVR3+h21z|)=h!0b0PSXUQz=+9S}3cSm1_ktP*7~z-L9*$3m%*p0BBE0RIj#t0-yBj&`RWg|95}85r|(-&Iv}TfMj!N"
        "WyRlqOIz_*c6<q43(Md}g;8m4)+;c#MjM-83q!-^!SM)Cmvr0(UqqT@032>2V&0!@he#iXBq8$E+Des@6xWHIo!NOJz#I!o`"
        "Ix%zXuP(;Xl#f32Ljz4zyBaZvQ?|A)G7j70+yMBm?>-0ejx+G5KwIj31iuaMD7@|kO}<Ni<h3MUVAG9nJ6|IujN7HN>#lt#("
        "`=cM(*8*x2iU})DOmaWZhm{0OM35qR$uRWxlqzCqvsms3^l{leKR<wzsz>O*8&Y`Bgz`zprvB8-}tz70dYo25d^r9c$h-6j;"
        "$VbqS56+E-+FNbnG7Qel%E%V_A_X-tddO3Gw;f0v|ii71{Kc%e`UfM<+j;Tcj+ZnuZFn3?Tv<<)u!BYb`jM@q#6$BFhN&K__"
        "uYZPK&yn?q7?;1vz*9wq{c4oj}&vmmugjJY&1p_WCo(BPUxs<lpf|mH)N~Nr>k!qWQx=KZc>FwJS1q%lU_50Fsm|>oupSr+&"
        "HmPYTt_2h^`#}^K!B7HHLy2fwgn!UMfn$Pk9D}~Sx21h4ClkmbVN?_l1I7(7AKWh!tNe^}<0QFhOF$DqHMd;RzQCwlTwQ8^*"
        "0;ChxRlXt%qxgVCrRe{HQOzFBbY$#zLJ{CWVBv5I}#1b`4~5N#%^vpR;lIWkWWvWwq4I!K9N$@X?vT}dPV!_>gH1KM^(Wg0&"
        "$-PwT(4yZ|$zxR@IFCZ3f4W!_Ej8;hz#_1wcCO<t}XFaZ52#xmfAkQ>nv=@!WGIq;|XoKoA4n0%ryo1R~OqO~Q~5s5xKAStb"
        "~=fq5I5u6lLH8aE9EGpuo%b;Vl>bZu7Ks%szIHJgGgu+RVe=fA4WcX+sO?N;O7N%0jXKm<WN!>jWfeV={p6;yY0+!Kic6^sz"
        "K#kt`5?Cfm|w!oUT+bxGz;QUu+<zhnTQ-L!B2P?;S36sPmCzEP3WX7_R8EbYt_#_|%1|k}ckT`iZvB|V&xjb@r47+Iis`Wn`"
        "o8|Hm+uPn1Jqv*&Q_l7JmVzMKyIfc2uC0ntSoI4lptPoiRitviT-uv=Z?$)+wsXDMq7t^P*LP5TG^&aZVC%Ch$Z*Yym6R&tk"
        "Y5(kzVE;Wig7<zRB&^0c4f(AL<Fb=NnU}7OLpt@?9#H?SRkX66)p#dEDTmKc}zuwDl8hjB&=KYJxws<i?Ef42M_G(`a&A5J2"
        ">A_SA!Oar)MEkPNZf3sHo_<21yNpp7f1}BdrfrQl3}n2Y^_>vDF`<@KErM!*cG4eKw``<-7O4-1`Npq>|1Wp`{B?<XZ5RoxM"
        "Y?L!&{bg&>b==S;S>Qpst+i|eRY(Xq^FpCcv3{@mT&mTn?85qcNwJyqLQr)Py+S}jT_M}WDEM<Wjea~ata?zh_`h~8MGx-C0"
        "%*K8>0JUHAJ?Z?^0sVc0JID{WG;G3jS174iZL*WAa7=9(J9tkc`uE-Ws;ph9;msi@y4-O9XToiESbHa@CKEjMG77BU@ph<4A"
        "FI4ixH5cFuNdmD+oW-k~wt>NC5}nU)+)V7rqndP1fskMyNI<9%-dtU&^Yi%W6WLkz^ww6*e*EcMP2FPyi5tRJFYAN7B>}{55"
        "|BgrL${1h4RJ&P2+?e%{i9-z1_~VOj1AV%Sii4*&CgN%K=z8}1c@w30s)!hOMUPvzE`eTyVH`<Dk5J|%-Uc)u*>6fwFLn+{_"
        "WrW!Crm-O0T)RJlBUwMrS&)&p!J?tr$6>xzk`Ew?fbR=bzu%<AXhKH)hbS+L6=0tJLg=AAYi4w_|&U4`ldwfJFPV>W)3x-nD"
        "EhW%ZqH36~Ne5@CYLT0p*{5#pF870%A??DX=+(wl@0yCZ8|EG?ZL+J2#KkGBu)$)m?UE)T87dS#VTS=xbYFu<JXL9)RKv=B0"
        "VczC1-NST#D;{5o;@|&2YtJ}6N*F}V=QTgT4hDer7rdG!JTGU!+S9W%KY^&MCUVrwPef|62TBp<2AsQ7*!a?NHDMiRQZ!l#4"
        "*Yy9kt?ga4D%o^r<GE!8F!Yw|>rY?mVUZ=IRxZ999ZxOEbwm^P>iH*<a2W0*+hkU+A{blKR1e_mCfP=9OPND`ds`*tle06sI"
        "6JfcaIA_C`d&6%Tc#AThldXplyNPS>Bv%hN4j6u0{$tC_zypPZ<bit_Fm0?^Z6GFrbEy(xE^Rv1VoO;t@ik7knuY^y#T*VZi"
        ">;Hwm{o1&rY<SU=;X+L#J9s;DzB$?;WXngj3`_C}H!na;apG4vy?U{)d0El)=27w%j^q`C`dly?Esn)42~pWHVVS#L||mc)-"
        "Y^e)aINjYfS19<*kuTme7@Tet#4pmA|zIH;PURoJ&)y9Z>`3dxL3R}sst<F>bTAbb+{)=hVV>8gSPT0RG31AgGgv!)daDf{E"
        "se^lm0B^HOwy%R7`$1}@rV)lIhfeZ?Pm)h40r${K2YI@zE(XpGWYqgJF9PQiJzyF=ikTm}$GmBQXY;*X?af-!~_77Tf-`n>x"
        "mInt1mR~u?*><jEmR;G=_O9*jZCe$oBPN(86N|5+c2KM-Ipg`WCq}fmjwUj6h@+DbfQ{iEkPe%UCd&LEYvk+ZuHga8aHN(YE"
        "#HVuZMVK-#ls^RT`J<5SPG_M>swX3y}nc1@0-7TW3@ug9zJ?x4<8-{EpY6O<7I$Cl;cS&?Cb?Vd?%EZJX$nry}PCystw0>@#"
        "D{S*J#*bsc3)yhd=4L-`!kWe-LUm=B-@v>^GcN{D1D+3PK2MzyJPw>&`|}A8`Wei2cp$FYcWrb_1moKC76`Tgu}0{MB!C|KJ"
        "U&2Jh5sR;iP)xOSh@JCM-k)ukBrhW5+*cXn}kWz%L`&!W>F3ee8yK6vm*38`?aP^8SJcJyFRLqP;9;K4q8cxTJBJDflM;ZHt"
        "&hmIhO`}38mPn#7ar$yU)P?nv+Hmc>x{C6a7(>2q4PK^4^H$Pjwp0|JZ_y4u3jM#eY!0GV^`{emcP5ja6z|leTvKswW&)|=L"
        "`jh?i;~Ps+L9n<LQyHsn?|DTqk+$1R&eA|LqERa&IRz{r>p*AD&DFt$;2!vfTD>A?N9QE0X1Mn1TvgZ)A5QF-H}B1cQ%la5R"
        "tac%@)osE500!{E~o-C7-Vg)01hiJKd_D_t=;Y0+qZA+`nqX*2RrtMKm5U}#gd*Um@DD<21AQ86-w~3%OH~zbtmBPgF}<Rm8"
        "sdmL=YaT@A1jfUVr+`9zHr!Kn4b{(`u*_!QLZ4$`#5M|17D(2Y%x5<0o3%i_<gP$>!Da-7Zz^A(%XDAe0^>c;+^`$3i}*`(l"
        "m2;||JON?y@4K6>=fvgxEXS}hy)yRxO3WJ=XdbSRNGJUhR!RU~fxZqM$<Gg}PIqV<LC)_1M^G;Ig_`!?eK$75Bj_I7qPMA5i"
        "ysIc<azrL~EZO4D|%)*K+ws$j_SiurjqjDZ|JS_<}_INyBTOppdA&GW|puKBve)!SIP5$8@{$MX(zSR0xqA3M3oHY_0_A2(9"
        "*Z&ax*+z?%mC98G(#PxfRwRK<q-?uf)%Co5@lw7sHlAvNILGi9g^N^5ul;ZT^!GZOGZX;Q6mn_`wD6N+=BJB6%bhZRG-};;+"
        "m26974#+6QM)?5vi`{I;lsE+fBaNQ8dY%omvo9hbE+fkB>@=N)$hLh*7BKxefi~=_UO?Qrwa+>&SI~3YX3;E10WAFR9aV^+g"
        "t0knzo!S?SJ_9|D86&u-&!q{`nibIX}0(>X!ZP^DphUpZ`Xcf_k}PhdX<cvX~)4e)vG-sHs@Yru~uSl4<+w*{8O@wIeM{iHr"
        "Aodi`=VwZ(X9>%~k|5gA&SnVjWlZvi@=Ep624S-;)38Nmp_3V}&)Xw7Rj@F%vnz2|z2YqPzrf@Kmu;q}F5uWW!c!OV#V)A59"
        "Z^p`7TI;ZcC?fY*&*mkvGzyI<pd;aK&MOPbZ-!-jybz`@eSL*d9ENYcp!L}<k-PeXpUnB5NT1i!)adT@|rzc|d|Kinad-3#%"
        "e(&=1%%+2pm2)|J_TZuI6Kp1vR?8J^e`ntcv~*BBh{o;V!I2dZ=j{*l_vbG^vr;y%5nS$p@+%TltNC03U?H8h<z!?@i&!z6v"
        "qCxxnTACmS)?SqSXzw$lniFEwCl4AYu?=HJwJK!)IR&<r8NOQrZP6C#gfX{-qyC|!KpABKV66iDNk!4mbU3|WFOwVv-dw=NW"
        "bj&U;fq(ws-Wo+$+y<KAviQQ_;Ad`{C}s<yrH^T5C2Z6AkWX3NZEZ%94?&_RP!YpXeI;&9>ShrCeU$e{^`Hdq5DKy|zo1kD9"
        "=IVK1LNw{fp8Is{(7Q>)t{BD0yS^;&J~He0&)0b<9!zVCrlTG$izSAn2~v1=+S2<~zZqlr(T%~sZLcXe;Ia@9V6@zM@<cFpE"
        "Xn~lcSZgj+RgwS=hP__hM`t`<YrHXA=>y}NVteDB$<>{$?_~k8xE%w>-7xwbma~XWj9M6OH$a3Oz1G!|%>b07l5x7P6BSQ<L"
        "ZeM}#sM}K&Yc?F);qJEm{;S{GPPJx}{?M*Y&uu+l+LNP)_UW@vwD!!(Z&zzp$(4lD$s|(RXSA9*t7)_~^99@A-LZO+y|_{pV"
        ">6%WdBfMkzvC<Ty<$3-6@<N+4AdT*+Y)2f8>-z7Mj~l(tz)OrvWJHcG}O!IlJrDrQ%9p#uheXBd&g$OiPjrVLf${0&g-5}e)"
        "(X>Z{L|MHum)4WBcmWZ|vd0p~W{b8+LluYj$ne>Fal?!m}?}_Y}NiqGg%ttWbGoZQ8dDtzoH9u;2aWOC?@|X3Hl1zVtkID>d"
        "1tda0tMi~Um}!!DHde$`S%m2uWe?UGHze)r{9Rs(Y;ikzvfNfuX2;ZAdK*fH@IjafRDuqstz1j`u$0IxD;e=RJITE=p%dtst"
        "<F`3!Xb|z}X001BWNkl<Z?w)<|@|At@>Xibv#e4!=vz1F_JvYg^7`75DS;We@yv+tvJNs~KXYWt-+;(d__Tt%d+o^16U0FBI"
        "<!m_B^UNkPwpC%D)?^bom)IR%vz*Rt9GunL%WKQ06ZZV^6MOdXu_^<dMpM_hiy!#nH?lF<5QqS_>)Wa(ao@Bdvx&5&<4Idh<"
        "~n=W*ay4&wj#0U^%MwjKK-2XnwajZkV#u)v9f$BZCN-4nUrKgdpNOaf8c8emTNe+PP1)~4<FjsU;bA1gS~_=IeB+w#ca|Z9U"
        "dwWo(}pJS*>huYs+?OHMCuX2|PbOv&Qv}?bU1c^>4nir$-MpEW|qEd)Q;F8S7X~XXOK^pe3SCGlLIws-v~F?r!b!^u#iWxV?"
        "Vy(!PBCO17|Zd1ZH(*U~*E$$mnjn*?h#wJ$z<ZK+t?hTWbW?H$;I{R5o=o<lL6vj=+zw!gKj_2pX7gx)L`HUqmkTZjXb{m4G"
        "!IiLu`nZQ1_Zf|ARcm}NDu-ms@vn?NzNu;e--4zCyb6Y8tEEUI(Myy;Y*u#SdHtez|mhw^9^HQ#8gKpQ}{`A()j!&(SjN50Q"
        "ypZj#m#dc8L~Ps}$o68RV(X3UZLL_gYO$<+!MbAK)uo9i?DqOv1)NkoZihQ{?OV>@-PMg1Gu%(ko*W(8Cy$@#-XimrVuU9TN"
        "T?@PtJdvkcVG6Ov&wUN_VAH?`uM4Q55*4lv!E?Aha|B+tVe|bFEFWrzhaN#pXA>WaR<%=Jg3)}ALsp^KYDD>9zC|*`nL0#PK"
        "VmF<y^si9W+vOYpPq8it<cSwiwN2&yL@|*S>xJ=$So#^we_6tduMGtbVIw@vVCGew3ID7GNU+o6nv<wa-8Q+|Eyqt=nj+Rai"
        "y6e0x`b@Ambr9slyq+E6ys>zV+<7+#&7Yvb%}?b`Fl&+PlbcXB-Sa>>@KrQKYdD?;9_*VMK-JwCH4!A=!*bZ{(={}6A^U~H>"
        "sz%NA;c?p9g?7bUHtfIP^H{btgy+B1C@Lj!9ml3<Uyb)_Nk*Qjd(x6KT!_aAVgiUGP-Pwcvg8kjsf3Ty&Lwon*&#E$rB|4L}"
        "Rb=7q5A`y<N&(n^B{5y!pop{58XfdHYLh;D{zTP}(V%Z9EPlcdaS6-^Z7w!zk6v@sx*b5;X}i8S*L@YU89Uh7whr88=-yBg9"
        "t6`ovzgUOMM*TZIvxF8%IAdPD5dgR%WzU}JoLc{?)%$s|Ed-N)un2-r0lkH-L#*-`N8g5E&J*Ze`ncTK?a+w2E(Wp6C$nPf="
        "UGid7TCz?Q3f{T2?Qm?bBy3?2{+Y?a%+|KZ+&%o?1lGRB?-@d~g8cp;kcPKy+WwGjs>mZZ>SEQWMZr)47qTogJSjQ{?*7^_q"
        "SUXBxJo$gX)`0<4SUQ>*7o_UV&ndY)VZ!2-eC<>|S~<v3Zc$NT?FB@U%xNg0W7CCQk`kmr3TJ5_b%ULj(ovO9RlAO7+$_GeA"
        "g;ux#;yVtK}IKF%H#zx(NHP#VJr(LKU<IMqPpZ|36qrH3gK_a&Q@b`ab&!0cnz5Mho*`Twwi_9?~{e%`nd`7fP7fS^(l=xfC"
        "rhwPYM#IWXBpx2wqel-EoV9Omb=~DGW%ZnbpI)P-)+d#ma;4&Ane(OHa6VTXd+_Lqj3m_(s<s5AgMQaWv=Ot&;nWp~vQFhp("
        "e|o!or@5M2?Ssy(e<hDCbZOOjq$9LX@@_o7i)X_;~Q^1S1NY2f1t_;8D``5PVWIe2hEF8nl{4RCf%X+Xo=r6Z84nL-~P?t3S"
        "bPQHO7pyOX~{!4psCeB+6g_DK!S%KVlAtHwlAVC~NW-aQbJTexm2eeVo64?-U^;CQ-|lD<<XK?pjykR|KT5N@_Y||KCqP3zz"
        "cgXD`*N`uWWp5$1B<zyJPQRqvPcnU#wri$sfB7oY|JeQ9Hnuz<w`D+`h946F*=d$E{+!K!=|%T~%3RsDJY^DnB9H9LL#pZ=H"
        "sQ3?*1H@9ka-Q8S?9)>-^A0=D!wcT8iV4kRQ!j$+YkDuF<qsR6i{@;JPpAwX8nk1W68rq6N_)VX4y%Dwr91y{#Fi2y_loz&D"
        "s>lye)j$1ktZT+@QVo9e`R599+pX3;K{Nw6IH$YITWj1l?W?c8(&Ttz<%0z9ZOz9c**GM-9v>a4Wp#0OZlzp7$-gkalGRBls"
        "iA#6q}7iLfEr{B(eF~hWvO1ZUgz4r`{p|v4xI4$!O;^X#Z--`O5u#b^h~CZ;KsEtyG^F-XLfzlu#*oL!Y6<6;xjwk+L7J9yJ"
        "b)<rt?L0xLhbYtrE}~uye@!K*AeH#9@1xkR`|fK69|YtNng?a;E(-9t^CK$=lKHk)<OsyE-|u4`-(qNu}((SXKfv?hoykAAh"
        "n}uU;t_qG|`^hUXI7tgX{-*>XCOFJ*sY^NN+aZIx@bRizc}!#F$}WZp)tuC8-BqC)Gsjo|b4Yg_s^*EU_nY&doB|H1Bof^*g"
        "k7=TEDX+_g=OSta?t9f>QV$Iv8p3i^tU;bBu#c)6TUI^D9aj9(Y`ULH0qClA<$!I=OFcd2krO<$~&F%G-{L}CM_%}+{2>3}("
        "7^Gl2l=BgpZ>-<w%8nDv(UGX`Y$=JL0=76fw4;Lq8?;&$g}4=L$!2BWfA=rC2P)UZI_kQ_qV`~aPlHjmoSRBN0@%lp46*UR)"
        "h-0}2ylpwEsNQ>J+SNJ3&l#^!NC6e|M`EjV)kEj4HSq7<U(Cx0$T#WOroF`|Igq3EIjQW|M<0i^2rN5r+@yZ{}fF4y6=ho%_"
        "k545y-qIci3=DHwt82wo<uh&4!P8f{+!{dfdTmqv6P)XvwPtNgIObbD^>^K@5@sv<h%Alo#2^x`}RAMv>Ab3-$9)Z)|6K+YS"
        "y6g&Cpc>5RPoH&_ScCDN&k<YxfabLf~js??a2i`(}<{-lYx-~aw=frSAc1A4u^y$J|S0UrZUjj7eq>oGKdZez@T^Xj$0mTVl"
        "+Nd)ZOQUGA$EaiY;O193O<a&pU$1;^Tn$7I;=31}+^u-IS*J}!DZ?11Ffj%b{8G%?GT-)pP1k5cIidHC=t<mk;hm#Y@WDry_"
        "a*Q(u*vaOmm(M1W!>yFX2L~uyv>TP0)oT?wb4G7DWX`A#Z;(%k?CtH#@${$;rPG!JoQgce3Seo;3gwDzZ|~gGF${(-ysdUuK"
        "o0>oPUEg+%~n&te{gUlo)_d>rjwDfL<|zo2;(JwuYicsOR?TQ3g457G0M@Gmsg_IfJQ-M+&4EGDp6ovuPb}%4+aXXDDQ`q9v"
        "sT!lN0s*;YIt?AOEO(2XDY<bDy*b2}C&@A@+jj=+ps@A;1x1<i;b$>7A4nEE60@%Z1BiKv=x9<5PMBW4!-^hex)%vuE#*k8K"
        "@^XsXL;EtrCX6AL^9Y|TE(pU>yC##{&cxz%dwec_Sf9EA9Y5ELt}zkn-;^8&sm1f#QNj~_o$kR@`&F=uh0AcHf@BpQLWrsyz"
        ")Z~$iV0=RQ6Os#SsFJ8XX=XSbn%jVF+iwn!rX}9%WOdEnVIsWj$_V@N|e{WwyAcNjO@5_GU{n*Q3I5>}dHk1PpOlGn<E0)T3"
        "b$umrPNwOgoIs`o>>U%M{4PN_L`V57n8>-Nu7;zb!0ZG>rK01lIIr9n<h49k&a);Z6P#%uFwx{_K=8>~;yH7!X{|hY`c%O@z"
        "r)_+UU9Np^_mh!B{KnwK5Nf<fs2Di<L0&@3JoPWiG;@8r!%laIRS#PBUCSorIIBRaXBWk_H-sKVq~mvNG&pkSs$en5v)dqrJ"
        "^OoTJrv!wRX3w7X7Q&uVs@V<m6eSiqQkm3<eQUI|1n&QRk)BjcbAkndAn_A<<~`h7MMahm&{#2N^)(sXH8kXB;_e7Shawe0I"
        "P4-S6}of)`=o+HGO+XrEqRT*|I+c2e1_Y(plSwe#}}`|iiLme2b{AkT4uk_m$qnXK#=`wUxA10x%Y+U3Qi?8DCXmQR7By9k~"
        "YEKk3$NnNfH{{syy?NrnpV5ooo>8IM0ocTu&pW0`iz0!JN6R<zd0obu3n8SKieueAitREkr+0O2^pc3pWu8Tkidymc9+1}Cq"
        "6QqFQ4RK{c)(sEkQo%705e5L>e|RrBsMoJw>-nEuoN0|2q9a(RI6y@VJH_N5t;_n(jt!|2&lj>I=jS(~P9kyR^RF(iv`z$i>"
        "|=Zq{u5im^{}o~)J1?TL2ahchqAxyCEmAOu81~;);#uyvnmCUc*5SFoN3CDXG&1S+W17eub+lza^OgPaveP2wFK>B_Ttk|HL"
        "S+~0c*_fVb8cvhF{n#JX7`|dyub?wuH}OA75Nu$QE!mi5L1*O$P(DRvlYgl`;WXHJ%H>x#%&ndAq#6w*GWtZ;#JJ^i1%N%@y"
        "|_m3|l&Cg3qMRwxyH;*`BG=-c-0j%*K=I1V~-N59{*!NAv!HNtMQeyjy{ooi;V-`reVK3}k}zWQ3k*6j}QgikpWWAMC0JrpE"
        "2JXbnVNRZLm-P=3R`<$GdYTt67Ko;<Wu`i!J{Kr@-WxZkFPGEhXFKlOjSCf35PFI_r>=NxU2;w9Uvs#KCW3pIUGFPxjDrt>&"
        "+uj}@%V2@w$>s~1KFs9v_R}xF$T$}(6=~d6>UGN(m{4&d*!gN94m1KonC<)Hp$%z$#iKT+-wd-cWknVbt`X^<Eo}vvW-M;g<"
        ";u3<4ofCPVZkBc^G`0$6*LyB6=lm1w9YxibBJye;>~g15ElxExs>noI|MA?oaP#Gh>9-_3IMKyf5XEvoK5wfBlIk@8Ou`z+?"
        "e&p0})|Lh&Q0b0MI`Luq9Dh2qPmlSuE_w_a6j&K0JD$HRf~6m8zYdp6NPxZImgqN<|=4jqXmT!i&*`0C<j^48rdG4Dj{@9kY"
        "eY%&=j=S^y4)53O9QD>J#J5|&Qd!NW(^=rC}=xOP(aHAV0^78j-kP9m^DjHEMNS%ZJ70_J3Gw|93g7>gtm!p2cwBmPJznye$"
        "4w9#~?YmVbUHXA#=xU~LgWJix5SfN-@uYQF79&LIsK<E-O=|+&rs6GUl+($eiX9X^aeSuSBU3fhXfzKst;WOA{llk0s4-WJU"
        "@Anpr?7=f6YXJ{2TOoMOKAUOshc#PnBD(G=6T?)ovRS*nYwB4XK71(IjRo%$i~H;53@9*NmXh-Vcfd1hwAupaQ$=Qvb$We)d"
        "6_~3biY7{P(z4O-8+BShwL9%z&T6&-d(e0XBU_D#g|{|S?~v-1NaKW;C+7re`PXxt>6Ok!ek~RVfEW)(@xIL^}1?(n~1>jrG"
        "m~HPM&{rZ|r%<VoTMkH5yIrQ=TE`hPC5;d5){~#;$K~ZH-(P>i|(Hz}(eZ@?TU`P;p@GuNw{f<KO-lc71ner{@<|s8pnP`|k"
        "KyfMBkl_w#)))jqCNYr;G_8~Ri~18aoTmk1+8zru%Tlv05)&!4|JGyFGu2fM_*aCX3mK(LHcV$VQ9fxaVqlQlpTndiX$F)fJ"
        "w`u4{kEnh5aZTQ~K{=PL@9eaOzVvnCavHq~H^Tk;Kqzqx^DzesjXMeJHIfq=&N(FvIyj>QDpQUp-JHNb?Q*XB0a*mlo!M^$a"
        "JNx3xuWUG(*lnvNA!YW(>BYJ1+|J&<_B!iv+i2Pt-P^4#tJUgy9;_pFQYsiI1BhsIt>?iSVTW9@YN_wBW_+K0!XKVFXNPmcH"
        "3&x&1z=y$+L4sAZ+Q+<sb#<`7Sl7nzP-~_ZUO?@SWM3{o6Flb|MIOpc<|6B)0vgZ6<sIbZE!@``Z*JcGgM1_+P^;>$}xgf=J"
        "Q!MY$SU}&v!bp?sz0UP|oa|cOUH2S1)z%+z*Zyn+5d=)ERq6`_}0X^lW(j)y=JK@9kQS=NpOIU^vo%80(xN;LYY_6Ex#b;sD"
        "ty6e0o9@l;Itd29FjqBfxN!a3)&@G-*ELMo2FYb2`gL4+-WRkRg3pSir<bvpLp>`Zosgr30^&QY#dv=67J@}W#>^V!%TiXfa"
        "z&IC46RMx@!_l6@8-eS|}fG{qN@_}qJ)ydUL)kf~6SgYF4A5LxiU|;^8#ECP*K7jPR!=TsJmj8Rc(9hWm1@NPXhnCG2Y&0Gy"
        "$YeirR<W(@YriHYcTpPf^N2m>-}3RWB8-Q2eRpF|Km9~_KAx9UH=;2GvP$gW99%90oCgao!roNcIs}HThMnBpSfN_7YOU^M-"
        "3%u*nmXfB8JR*ul(!7z&d%m-^8gnH4G94lI7DF7_(iw*bJ=y2a3c7eURUeNUScA*)9=aG9X@(s?@!O%UPQ4|6WMC~6p1H$iR"
        "Z@OoSkjB%1UJoiS-6UolW*L=LWxv&5ySL%6F*}jBG_&Z)?{|0g>5Ft0kO=#?d$EONGqutbH7*C%b8NZ5i1p3T_V_LqeW9q8&"
        "3BT7NvT1#PF%$Wp~T;+ZlO{DEU<9cLVVqSr41;zxv?Y4MO<^<|8gHXn`!cGtMBVJug+7>#T&TPU!ZEa%oAk0thPC>IcsGs+y"
        "<SS#SDBJvg2M<k*Q1G0)i-{qaCG7+)!K%M@;C2WXZrIV?9j_}snSZX&d7YbsZe)3c}Ho$>*S63RjEpPkeic0Ge^LD{siG4>`"
        ")~6+~G3!BkhfGZ_Cqd&e5&5QXozci*)3I8jl%iL$n03ble@lyJ(>585?Bw#wCex~_kZLgogsloDBMXbIV-^RT%@}jef%i>_V"
        "cT6BkdYS()*3)_F_tPl&tiiyw6(Q|eOui+%ds+6vhsA+=9`H1#y;l1LZ=Wpi9kOw)S+}f9VgkuXdq>yNzo~)1S7lab(L*AeE"
        "Q5zPmjHNmV`3I+pK_2)tbNngKvSOYq_#%zpt!~=ZOOsuU4sSi)d6;2KE^3rUU^LG!m7Hoij4cgd>iT;1xc!!NBrN3PUF{r1D"
        "9E;jPNWaBNfLYLG>SswEYZX6s@!wK0`Ts!C%F*TDMYk(j=D9*Ep`MgyCyoC#VZ^pTCuQWRbq$UhOYg=Pigia}mFUzU{F0!bV"
        "R{NgWzzi(S@{hR4a_CTptw_If<uz#c1v#koW60`_m!}qec90>9u3FKr~)*tkhU1J0b`J&~>U^g4Pq76EmTc_96q?W+%v8Z*2"
        "7|V(E7}O~g1WSMfoeBce(hI-<BnkCx@kDXn=Mp`S*&1g_b#5@W#(?JmKUGBU!Cpt%g7z4;CQHCCKERa?w5ME4mI>;tbk5?|Y"
        ";|0K9t=#NXdo?A<b-Txi>Pa0ZX$sBeL9v&HYU8Gv*?Y-_UzdcE9Faebqhi7L{$<-;-S=m(nnKHni!91k5K&|ORi;VlO@yu8O"
        "xW-5_ldUKNOGY_3utj)dt~nCsYh^9P_!+FVMsov>!}2bN=GNpo^r%))qrN9&AscVwqyama&BP-QB>6VP~uvRX=PN0eS>&UBr"
        "iTHk{7v`0`v;Bk*p{i<q)iENZiW>7FU)R5a#}GJ<Ses2>QBBRrq%$*C#?$V{<k2~1f7;meMWRJA6_X2>L@t5GtHR^x{0H>Yn"
        "w4yH4jYA?01xA8zfFqhYw&^E-zTr?oVOj)*Auyi_a*X^bp*?hgR33x<WYte}4UHClg-~=6E31lyAGaOk``owFqBvd+C`2Z?`"
        "QGz$Fi*v@{8PrVWq7|u%tyXq?aj8lM?<=BNf>^4@*oS~xiOLUll(sU}m5|69$L4m;RXu|LP@+qa4EB<t6SNV#owh2r*kzvmj"
        "ASFAo8WbVa7d0QYImK!HGr|OuaMi*bBwwF><_FD0cx{ltBAJ_Sv!2^XoA0v*<`h`MSp0^X!Bk@f+UR3U9x`NuBGYdWL)$cyT"
        "H`tkZRjqL+5Zbn_71`aM%es4zw}Tq|V<>v#B)*TcMKBizoF=);5)z2H0~d?7qiL=R>@JfVZFn2{^VG!lT0^dJVcx(~%WwHBH"
        "u2NPu8Alr+LOvA4N*bU-<ytPg$*JKSk??fmxIa`m#sX}_n_HiiLWxzTf1ay}YZp;A>qj9;BCrh3lP_0oo;xm|$uOgLP`xiMD"
        "?*7#aYCbHSmp)FNZ9VEWN9}XE(NkpvC?dkmz+;1{&(KIw1eY<HlEjdi85-y656&<^@Eh7<|ES-IV{hLZqYzd^#0(*~6kuV-$"
        "R7e8i02Y^Uk|h;X9DVX!fK_zdR01BsaROh<Mh|ZtPk1$kEGrPHO%+SFio>u!x8}`_jKulvttInLF3Ez5N6XfhE|;uFrHN7{d"
        "?#YTbqCHLv2w!)vsl?i#GWaOq|sEIiP-hchYyNKQ}FOGN**vFYvg@zPi@Fy%W+X0s1UQWp{>?x2+T?#KwFW40-|}o6cCVc`w"
        "0xR%RC@dBt0H^i)J>Lf$V_0Sg)<PwPgo;j$48PgDi30cMcs44H3684i3d^qJRid$;oPIv+>lLtG=ZZ32Tob5sg@mGAP)96+z"
        "rc4>?^d+F&-fn~Sz(OC?)I*S3<dDH>*R$xi7WU}e5*s*F6x+2Al5j99~jywsFQYtT~$FJqI4StOmZ)yS&`!)8cY=(1D<K7)Y"
        "4*vqVGzcz$yf*_2)1GDAdLvkyq_yE9#?2tAs!FP)cBAvBtE+ZTQ<HahA5Bk<o`*o~q=Md}JEuGDL0Qn-VNy_1{@S`L#ooX$`"
        "zl30NplpCM5Jn3e0^CcTjt+GuVE3;SnI4SV8m=dF;0Vm7l&F&y%jDIvQVVglu>N3Z#c0G@1Sn*u;>latCYiKVJnlScj5{MR8"
        ";TH<AuVW6V$j#x&!s@{Siw^;70842sZJ`eu8T+2iC~8*W-2{YiV4D?Jjp<ySSZ;3-mWIkXx;YuLuLQ)l7&-%k=e|8{eg9;4z"
        "E|1W8|CwiezTk)4km^Tf$J3cXrUsvBB6$e0hJa`;xX_yK8$u0a8w!%oQ@$O%-gsiP>_7uyNcB2c6i+F^(A#9}a9Di`p%%f*|"
        "?9QIL#Kxw^i*QR0GQC$Lu_K^t;q)}O%8Khu<FK8IeM3rd5Nk{TEwXB;WK%T#>8jgcs<7d9HgSJW4G*4DwE70NZ;Pr6vPz5QK"
        "F##46JytNg?t_XTdlh;}IS*P)8WfLYxAxND~Ed>T?FtzT;Apu<fFCR`cUC6a4aM}<cMzz<5osO_phlfc^aeg9jX)zhjb$bh+"
        "#PYn=mWFPVvq4Zg8q3Z`vKiSF&Zb(HIHaH=-0F7h{Q6o>lFS_^Mlp)L*B?9CG7R9wXx7(NvS8?g;Ta=Jc=%oH&=NgG0yCz@p"
        "-TzqXX4qcm8gu(0hXsN8&Lg-8%-1nob$LQ3kd|ds~LeQnxw!qayk7D>&JPM0!AWXr?)q@yS-!C`CJqm>~C;XoY($zY&~$S<D"
        "qa<g1%6Z!>OkbfrlJ;tw0ug#8mYSWSw^nR~EpgNI#i2_Egs}+pH~HE~#~W8myV<1xSQZ(P+07Ac(9qomLxL(o!T<R67EKP|="
        "|Tfki;9=R~Iv2E*9DSXgPhZmHtZ*73L%>vc^i@}3O4V7FLbaFet>NyvBy+FeW_6C7gGma(XfHHb10@E)H=5*>x2s8rB<Q$)b"
        "`ux6Xyz?!{*b;iyLz`9`X)b0(SC$v`)idWK}M*eMW!~WC;<G$X1Fq_z_+m_E@?V=DFGgOgE>9a|+!Y?q-1eil~mYHN;udEcw"
        "TOo&DwVxm20_pFvzk&cqqTd0n3{^)en+jT|V@u^+>4jud#PC$78CF<t<j+YgDAGXQy9AgI#Rks;b&mPMlBi+Oo*$1awuxGof"
        "fO`$BOCkdMa`ykju?ugn?pq^krXq*?6#o+ii9*T@$qrnBt3CL6BKw;cQW(#@FrrNyQa5uR~ySDV|EAde-2+M7=(x=^5DeB!5"
        ")lSI+e9Wz?qiCW=QYO={<NBMV?i-wn0K3ClkidlSzvV?Hu;vvBq2J{a@XJcNtqBxsGmEKs(1B0IoM>a<nMm#G&h#PDU(yedA"
        "-JVqz{^A`w@+CzeSmGv#wM{>lSdEj7B@VUndkRJIUiVxd#xeZcnsns%JU(n$h0n6{1D1@H{vxI&Jpu&P6ahU@1+^D|0{Y!Ws"
        "I2ZU)o76&XsX1?^Q)<+c@$76XvI6Rz=kD~8CwRk#h?>-#c<<+e{e)7n+clK?z+}QQqt$OGefJ&*{jYEA%7c&P4JesX7o<+xO"
        "qe>1Fp-lgQHy~qNM`L!~Y^o}!%t#t;aq*!L)J|4w`{swAMFGP1Wn=?zU|0#{v&1PDkjwJiz~Hd~R|&XO3V{Q6ZY3NGnJf+!z"
        "_#=@Rf!}sZ~{R#Dn@I&R&~9!fK*jMM<52w#^c}043;Bdrks$F0%puE?^-tf>o@kvvnLi?ZEOew`wT+ezMiFY11DpPTwKW($S"
        "6czhC}N>a5$dci=T7v;eNSeGHMgCGNp7;3OKp$Xuec+F9d2re*D85CuUW-UHoId4q%kR#DHfl`4m9K@rZ2#=`1ps*?cT69Fh"
        "yNTF-_8P0rQA&Tg*mGiqoLO7oJ|SCzoICnh2FMaV}J?l=B+EXdNP%e9RsOZ)McclV>;&>CFa+&al;r=$Hw1(Lv3`f6ZZf~=n"
        "EHqUl6xwh+8M^!2uce#|a>3n6)cE>KRt{p2kUuwUx227A~HmNKT)bqu9P-l@WkQmxklGd40MVYpalq=R^E2kuXcIkmFR37OC"
        "jP7pefjto1q@=A!poPxe%-TIj7gxf+6&6{WGc+-!3g#^L(inx8YB{zjk~Z3J-ZlY4N_B%a9?s$Cckit;7}??8VK7_%000V~N"
        "kl<Zo@|;DsLri$MemM3=vqUk3>H=yvgBX=>;oy7EgY0i1yAIu(S#~+$0w(*lmWI$8qBn0Xiu%|w%xaz=8xi+0$UQ=HSOnsh!"
        "x;80}oSdgfu|i5kN8U_V`p3Ftl1ja%`Ll4!u8s@Ux^OLialyDUe|=iL^UgP%sDHO@S^&#m&<HmcA`R4=d-G#J=gdPL=5KoaR"
        "?IHki)s^H;BZunEUK8cF#93}>kJz%U0e66q^OBdWeYEDdpK?)qA5#q%OiW^#|VELF3`=FTgJiG-@`wAiRNbO>6&AN7Z_*UoD"
        "1&qU7ynv6j7T`B?_oc_x0?%)e6*xAjk0uyX|Eoven=ZnA(8zWmtwVpjpCF=4zsAfCIBI}tCbR9W&hDuAATm>ZEAAf=2qj*6p"
        "@|U+Cw6DQK<;w*dFIIMZ_Flm#XEVg*@xBBXKpt|Xih?UBNmvgC)Dnq?2FI{<_|MU7Vz=$Kx)-4=5o-Vrd1g@s4NxuggUXBJw"
        "Gc9&>kNf9fcsVQDUow3MrQS`qI6-CBVQ+Qb*wuC&L8_q_6yey*ClN|zNq#Qm{6IY2U?IyGK2L}Rf}t(5J5mj!5}D#u(z;Bcg"
        ">Mn{>yb#75L1C_UKYraX8?9`srt{ypt>ka*eDL6XWCg%HsK$WoGb@p)t9z404UE?QG%u|NPtw71RdkM8%V`*93)h46d$k0$o"
        "q{@u43HuU$z&vFJk^eHUtH&*J~O(}_iqUI`?|xHl@<bV;J?xFxcjhlPen@SOy=s*cA3{?&NGhAR2Ef0ECBzE==2EZL#5HZnc"
        ">*T{&J%J=*jObg)1mJ9!752quRVakU<VB@8D+CX98LZ-@yHk>b47uS}{C3RTXppdo^(5+Wd8wNl^-uL50aZ*h$`QhM2R2Y^o"
        "gUFkkfzT~9s3AvKSPA2GVL-;>hKtI3b=xD$XPlT*<z<Wm8BtIP`#8Aq?BS!JY)uPysSIH>!hk01-~cY9l!6J2cX%x#l$6N!u"
        "kS$+#zDX#v5u_MU@+G7WR>X;+KvFRCsPGrn(zrW4HXnHUl<(`-v(d*f58~e+BdY9V#ELDUZ`+Ey30o9VT75Gb1*qcaJ|0mq^"
        "$^|(q5D7ipvY3)fJ7vCid%w;$u88^Rj+e-sk;TX8@u+5B326W@3;Q74PT4p7Yx|E4ROI$SEb`Ezw*T7v~ENJy9(r{gCKTEEa"
        "mLYkH16V~l$HmCx353!WuGg|CetMu2%?wa<e}H)yIlh%tPvy{=#_61UZwVFh=XX!`M5+93i0OI^W<Q++MG_3N!S9~#Le(TEH"
        "re*%I)8Ly8(p_&d3S}LJIU_US=L{PAp`&5v!H(-ilf={TT#P?_k@Nczb=S~7m7D@n7s}yVqCL-bll>XTs;6snCNi&iHC>%(J"
        "7T$7US`ryBk^$fh7-ybSxW@=~`CXh4L6`#2pmfjs;F!^>yeC>^3N#=#Wik=)E>ccp>={~I*_;SSr7?%dGS4d(vFQd05;Pf|D"
        "IKjzDtBsK%%>U_Xi<eSv)!G#gpk3#;Bb&(StD2-v{A&77j=7pCTF;3{297<Iv`x`OA>60nXP6dds*RHJZSg!hm-RTtW<Ik{e"
        "9ae2=Z7r@QSUwzLlzZIUgrGb(}8KaD4I1SU;X4>rT)B$5ns0u$>*+rJ-;*_7`z&0u~ZDrpl8VCQ|=<1q1^J>3?%Uq_e7KAaJ"
        "jiZA1YE=Z7<;iQ2#hbMK+}d<gyEe1Q3akBc>T{3A>&?hDxOf@@IGikUrlaA+sT7q+`q(ItfejtH5J>CT~sH+24jLlY*N_ie("
        "UN)?__0%XoTc;{-hr1K4U8=D1hBEc;|4f~LvF)XCYVs8)(9|fNm41<Kz>EY+xJ7|*se-n^#4<sazm(#%s)jJqI;*4YCBz&zP"
        ")%A`;J40Y8sV~?AxThd+iUgk_8)~aS*q&M{fq*M<2x3DJoJ!kdyihX5mo!#6JIEgfM5>UlyI=5U68a#X7q1x%Mk2;0P+|Y8o"
        "vNz67gSWShG!EEPeE@~({zId$ZNT@Lf(f#+)g6B=XO7Y{RFPS*AkykK&YT}VbRsX@>vF<eE+!`$i^$Gy6)h;!hj5$lz{s!VX"
        "LUOB_WrFzGOCGqB*S=D#Y|*g2x)L?yMhJ<o>9yAs7$rT@B~s!pq0WeMsaD=`iOCpBctK5W%CCgFT8xotc1V>`DUhV0g>}WBh"
        "0M84QiFXIZn=a;CF(ACNuX%50Pg1RD}3qjp_@w^I4mW$S{6=?mwJ3s8Ql1-ft3tU@M#k2ulx!+1?bE_c92<zOV^7*rneLZw1"
        "}_Hk*{9hg@{{PTXzl70=`0;3W0>5b6fht(hjTEQZP8(GFCaK>WRg;*iL1cZMpBf?Mx?73mI9Dc4cU5Ssabg&qyCHnWu9p!I2"
        "H@|+iGCbNTD!IFZ=X$6ds2s1&O<CFHfEW*k27_x=Z<#<f?v9*8EJk#`$GX$n`Y40DKXAdp#lR@IS*`S$tVtM@fuWhNn2KAev"
        "h{IgCNvxf;7Z&TjyOrW_(U3kxms5LCc+OZW4xX(f;XmBIEi6)5K?4dFvUw2obPZ`YA<L{#gql}c{t55Ko5<L)-%AGg?mfEuN"
        "-Jp*UP>L_v^nk>bN9tlcH7X>l=-F0<f5S#zJ6$#16(Njr0rcun{8Qybb`X2V}gr<L%HG1#{tYSK+>9kMe%BK10J!bp-KZ{{F"
        "YY|Hna@XSDM`I>g(xeqS5WVuV4XpP9gD2e>_|WqR*`c$mOUj+b>qR%0_$Yn<@^<2?eVPLs3gtbad{dJ@w<vQkN=o=19?tWj7"
        "Q`*nZ&dB&h&c-TW>^_stFON&M$;>ki7aE51-bD%X1DjAZq2?E!9;|UO)gn%rD7RkqfL~uW0puss(KnnCh-T8<>yCg;6`uMpA"
        "<N>B5@FF3rI8%LO@Gf2BQgM<&0@#hygHTu!N=PgLqW1taOf;zC+&}k^D(>-^%dmxeh5f@mQScYov{34Z--l3?ea28nwOX<9B"
        "!C-)$=*kmVqPB#rV9i6(U&(F&DPM9DM0he6R-Dm@cmEgko(XyCl%yCc89hXIT1qy42{f|$R?2pxC9gJAwD0P32$+)H9dX);n"
        "qr}q-aWf&wIsz0PN#EK!uX$8Dh9p#S1DJ{9b57;t@~0n6zb`sH`wOJsi2i<#z~*VDiTn@iV?8Oi%SbkQl-Ug?3bxijR^aom="
        "zu2%T~06MZ~OBn0>8kFSqkulEh!Q!T+D*yJ^dxDWU6Ev+rpL}8cRR*#2FgC-=&<G550q*y<2)M#n47evEB2WaN4*zl~8)ado"
        "0mNIlYs?zX2RNz;Vlp>%A*VNBo2=Q5HU76Z-TyGe(@eJ3p-|1BHUeUpm8hpD~!$>l;enFt=LU3Np;rBBU{3rA}1d=9gTwXt$"
        "yY6rp8-#EI_C@#%pubw!Qc{Fy08`C}Cy`(cZoAMXhcN(^aMqOeKLNHX-Kzkf7F^%I_JJ@<FljlzFYtu6410!@6#kRxX8b1!5"
        "Wg?K9dQgLg$X}1zNdKpa`)s;>xHG&QTVl>@t*<HPF|)=$m=Hn0000<MNUMnLSTX"
    ),
    # Baumreihen-Kachel (9 Baeume)
    "baum_kachel": (
        "iBL{Q4GJ0x0000DNk~Le000H{0001P2nGNE0A+AOqyPaEAxT6*RCt{1y$5t%*O{I@|DXAjtYjw6WL#v4B0==tJ3w^Y-V1=+F"
        "D`l^2=<O%E`W>5-oQ>uBqbJr00@$jELoMkN|a=eo2n(b+Y`^&Pu4wjoJr<iGxo%iN$@;todp&Ya-Y4=e!qRb@BRMbFGL;~e)"
        "`)F`N?lT<<I@^5D^jizvJ)uL|n&TFjuCI(3txe_KdHKV=wa0_!&Q7+thM;&YBr{-Ob*&sxXh_An#Wo>64%wl%N`vqaM<r88-"
        "7(eGrl5nQWQbKj-JuZ~2g){Q4b!#`k#tH?MN&Y9l+Y8QF2w!?vr{?0<VXd*58e!FL+jd)LXH>kaIBdkK5rZsO2e_3XJ@&bBv"
        "e*nFdoLvJ>7_*M<wvpTviRM7iU1xIf$;pUH?;fKGu#dm-83cD{=u<v#i<JYR$d%KqH*DDymyo~pFgCFxY=ib`Fvo}`rcYpuf"
        "oFDto3sFysh&)(`d(eZ4sMkgQoQScD$iD?qw~L58pnUeL_xX%Fe8hFW|Lg0#|J!$YpEvpFx3~D@AK&7KzqunUtbcla%ANo1`"
        "oYhyiwj9a<j=(4^8;>u?>KipIL^J#Cb<6TGu-%ef*T*6;jNFJ7uV(&z#B7%Xvq3o)~dt#`1<p_|K?3`+(iW5`r(_r{{Aduvr"
        "FliD5d9|ozW`|EIpyYvqw(ehExjL^2y$ii+WIxykAFPMHKPXDXibu!Yki?h3Bu#O|kkDzQf^fwy^(=M)qA^%+q&Pu<yEuJ=Z"
        "OCo>$Rz!9vXe3A(;aR-Y_k{b?<04x3PQ=b-D!qWz4Uwiy@7{tUE(d2BdirDMv3+M9~eC#Cj~hJ)|8Ie5E<9WPgN<W?gG?p1Q"
        "|ULBoNT3Tncw4K+|a#qd$D@`1HeFgpJ>*zUWpl8y`;Phhp&Q#!=C}U*O&fp0rUB}FHpSI#V)XXn_{R82?B<VAVwPw(=scTN&"
        "r#}=?Pl|{<c!+z@gM+BoMII!?*hS=zMbzygA`dW=R|h$Isg9HHG%|k4!~Pph9Jo=(;p<f#xw@Fc*Y5xNpI<e<zm7b=o?r5jx"
        "G+RS{tWzrZ*l028unZ<bKs7PLw74U`eqG>u2gX9`g(rF55%?kIdf(D0IQ1wSzj2y;<N><RHTVxF7g*Y<}=DV&6tPetU7CF!?"
        "c5%ooaN03dY}A!I5t-r)sB)5N8xY<*{gn^r(gvsJ9qVb}Pwh&L+A%jVxQ?oSIMn$S3?gAM<1Ga^U(Z_PkZermJP_xlzT@+lx"
        "7Py^gh~RkWU~q~=fw@}7LwoOZM7go>tJG87$Yn1}LNf5yqWnJOfGMQBDftePyRb=Hn$n+8RD9?ggJj9oUe^G-Pj-dQGO`Ru&"
        "qX8d*~y|YF-&O2B;Wnsfi348BUbLegjT`xG<FfFHLN>ArG8|`QH^j$0y4#PGa)3I*Cz{)8d-c!r?$?tSeXh}9-Gsm)Q>$*90"
        "pZ-`xJt-pcU?J{74;G?c7kQ8nV;7M>6j8T}h&<r<GY1a8v5}|mF5$@A4Q#sPX6NlDcHOCA{I-X^H|yAYtBSq1DjC03!|vO4!"
        "pA)~-NLo|riUFjYdCtPjnDX=xG+RSz5w9+{3Gx4-}!`3e)~S(<`uTSR>jV{Rcybzl+D+h7{9xmgLfD6)UDNg#=GL${G7Ql`x"
        "I*mpP(iGD=g1?jCJZ*e*05#+#hv5<rC~3Hp)hfEP2+!@<}(kK`H8?GPd7Z&Cz#O35P7v6%iyfC1TucKsTgC-)j~QV^SJ238+"
        "jVt4=ki=F*jSCph}zMxMU5fu0!)t<wg&W{mVq>ghXUp!>7|+gJ|jo_q|WN(^HXdcRr2wrg&VyjjoqTT6v<UE8)?r2Sc_Mm0z"
        "WG^hrOQ1&G=@Omx#ZmkjmjicXMOzr+c%tMQ)*ilHwIV0W+I=W_5tUK*M(vgX}FPFAyJKeJe+NKSxKck{^vW%W-JMEKZdS=R5"
        "am0bXClBpl5#jZL1X)6eG9{Ddk+Ps9m4Nazf*pwjDPp+uoww)I{rW=?^`wZ%gNL{W{dp1fy2yi!7`ur4p@_O&MC1YG*L;@~Z"
        "*;NeQXO5B8v4$au;M8*woNkR-B~mqQqwYNpmoYZ_jC!~^L82zm7?`YFb(F=IaNx}YzfWBwa5nx&<<({DT`yiG=!Ma1YBblN="
        "Hk1LK{VtE{AI$+!Ggzh{&IScYi+1k=K`S<Z=zit}o{BRlhe~Gp&;f)=!$z^)Eu<&Bd}s$%aV_?K3t^-9?z!m+;I>C&YF5IdS"
        "K?6HKlwV4^V<d)WVnDe`Zq$Ou3g{I~4#wu|E~@)srD8gklFk#3eCAJL%p7NKd+rgpc1*4cWRPrC^A1PR%Z|MP1Wk1Qjurhs_"
        "cqB%8(uKeIxj@+mfJTu#;&1{$`q4R7B{TFOPz|i+xCA$6`bUq!beksM>3G}~G$-aBFjNd9}_uVSS-(H7dq!{^-8rh%*S-%Q}"
        "SBk7V4c}#_klnNYwu8g(uA=EF8|uD7ESrnyJXb;Qc?;fiI$9^3=zTIYeR4KV)zLlcrfb?p&$NxM2{XOZM%pGc^j>t)ajurqF"
        "%8Bc6QS-{7P?{yD34;HJBkoTtPmVTHs`RwlECE;?#`+E^)DgnNfD8U191=fViEPa$b*g;yNLXuh`L=w<N?9o$n2l~{!`xNz~"
        "y!9xl>K&#S%Ktm$3ABDW(w#(ykn8_bLS+#*Q;~I?k5Sb>2z!K{Il10p?LTty2|r%y?LGtOUhSKB_@APne!$zU~R)Jdqd&btr"
        "sV0-SMtDStk9e)Vl}v51KLU-HA>e86pH+5B21TQ8Z}cE!knxBS_TwRD|#(>7Hrc-R$nWnvtav1Y2Ab?05=b)=*1(sA_VgW@{"
        ";ocR6=hnQHL&2)1CrNRFJUFd&B75OC!628XPfz{%;i~NOQodoS*0m>~Ba=WupdbMc#v{dai({Z7OjkAr+vjq}VlJficvaD|<"
        "sg`^)OY-K_9D4qp{S3Wiq4%41D#xW%?2*$pZJ~9>ifgw9=bjQ2{ds8mHB{^^Wz9q>-fy@Wc+t+tH$4o!Vq@^NCbT{|k^z-q9"
        "pN9_m8YDnK5b>ql$++0CYqno(QwR0*;X^!5e>?rd@A>p(6CQK$E1;t*>Vg+GE`m}mE$IA#}%x8#!SbwgU+-5Y$OxQkEy8Mug"
        "0~<K-%&o(wF8CWKAT%mB_q`DCT=2ga9GTmdw1$L>_k}uxw8&-ls<CJm_QO#8yW3`sU326ZNEs$is=a2YqpfdR^pUK#W~P{!m"
        "2SE+X=P@FVW=3*P1De4n539X{YH2XC%m@4HpB%^GQ$GSYa|jC!B|^Clg22h4O#y6C&Gm<?x~v`tsw*=I)TEkZveW6h~5)}8W"
        "Db-;{lpa{*dn((Rs!rWgctvLeyunOIl5+1V$@q{^qqt~D1eLfKvh=|C)ku_s$v9{S*`IL=qSL=i~;C(M@S$|f_#%VW__C>-$"
        "iFz;}Nmn7NUNyQQC7LaA3I|k3x{Mro?I=IxN8&pC6T*+b!>P_nys9uNg8v`N6CcAI^JQ%5kCP*hAkUpfo-`Cq<m2SWE+E64L"
        "s7MvZ@vFr@jg5PeEjzxvADm1iXjV&50=q#t`74i1tptw$OkmYhGZBw7hoPPrfj&3h{{v~%M;06A}6UVjjjV;e#|fV*2mwOQ}"
        "gBgTjR7(SOx!0WmhgLZyu{BOIdZ+in_n({@D2PQ4gqCdcrE$ws<d;(tXZM`;?XLbES05R$v%apc&B#Wxqz>BKF)`&b~L73FG"
        "P4B}HB(%0VsCUIkj8j>2v!szD`szt87s3mc~^gv=tDS1AM=#(_NQ_iJcB>lS`S>lrgOd$cHe@Bf>ET+uAF$FtCu#FN$pf*i^"
        "J+x0|QG>_Y3iS=X=W=SHlJd-F_25I)WlkF<%NfD8U2XPPj;t}<_$b*g;yNLX;h`L=w<N@GEzx@`+-e~9W)h15eTgy|o*7Ee-"
        "^?1*l=y^^{&pDIeMYZCX6WxFk>kbe4Atma*e3ZRXiZ|vUZ_lH+rwGOH{Wolq&K%@j1t@!!=tfJ?4k&3mUqi>ma@I`RQ4JKM7"
        "}1m4lZSD$i9l-<k<N4yj9KC$5fS+}Q15NT(eI*hpPJp*8`yoj2JZ`cdS0-y`ivXRfDC!R1c^5fd5;2BuNG;S45?3!ZkvtbHX"
        "To2J}$1mKQVlGn`dfs+2e|*EapF>i}@P5n7=`m@E^%CMKjMFNoH{nrl_xwk@6VP))XQw8GOV~#e4Ax@ID`5>Qtc_SVaFD%UL"
        "~Pqja!9Sg(rS`=V6dn}fWk5NVH|uUR5^!Vx1_kt{HUvvqcSPRx_(*Pi0c-3=VO*2<CByBVAH(0-<rw&_Y_-MPs673elAQ4gd"
        "r^qPkqH>%lrb1A#8H?sLv4_#+fbe~hxHfdnRQ7eW)IkLWDltW4iyJduWVhQs^6YdEiykY?%u0VpEp#*ti2y{jg?2cxkBa$#r"
        "G6Ak|LMtK(aYhIYBg4vL39yBr=+Oz!P5po#*H$w<7d^C{v(a$KjI65&NsodcXFP%SB%y3K$eu*7Er~E^G7Bv61iDg4Sy_l=K"
        "tX6#Dgmx!7CIA!fFjHuPqHnKBwIc)&K%M#4`=qPs3%249xlW^=!-|x>mm<2V(cRFuOaI8xuM%d<`BQ+hrGu%4qe*7(YG4deX"
        "WeccPlt>vx=_M2D;9a(RJ2J*OZHu&r}P(SlW>?bYn^+U1`V%3I);U56lz;QXvrYm(M8r)fk42sQdg2T870Z#e3dG`;3vbr;K"
        "QN3(*hj(2q(5A65TC4XsWl#Gb;vfA~H><R{|d5E1!5_!S@Hzy9f;efsPB-P@bCEuqY(Vfi5$<2P#AbGr%e3l3UlJ*=LrMB1H"
        "sf35lqsQWcSz@`~8P_oM|yzMS-k#pqoQU2~X-{muYEUv#llD9s(z?(mw;^v3b-2PyetM8rW(t9(!_w6$bTjLoqL{O9Z6{=F_"
        "QIqmG*6hc~v_=qMjv_)fpVY#ykR<s!8AbCbRD?5oXNq%oXZZBDpNaQk4)VPpy~E7)8J@X)6#JMI=N=VJ&)8W#;b8Fr9aZ}zG"
        "@md~dq_puru_SvC0-*j%~?b*P9v%^jku-^mL6Kq$yd*DY~s{IJx@+w-OBhi3%hPQge;!Ui+<mA6B{QhQ1uog>sASe9r}S(_S"
        "{&^*4Hc?yyIctopLt6>J&0?{Q6?U83Rj?lpr4{qM)}3iC0EZr-DFd6oHO7g6w|b9!HQZl7*H?f~@fb+7bm(@Be$hoy$UdtZ;"
        "=o<Ag(E|HmLlB+@Q9%02}epIY#q-Z*1t&7_H%0~(}Vx#V{g2tOyl7DLeQgunmS{_h*;NDzLXzD9z2SVl};Dxu{`L{_A;urx`"
        "yg6%0RbS4W|bZN#zcRxivDI)UlAnrk*FQQ%-c^D957m<G}qHcfqb-TzM;`A$fc=~lO$8L4eGvTEFf`#o@?Tp`YFn--d?}UM#"
        "2{-1EJW7W1FbvC43@A|zX=r<{j-5A`F#1Lvoi9|-{$e%NN6Jw8RLJ^_6m=`n4yvd=q-V#S<?OxI$kT7vaPX~4_TH{#-6=brv"
        "vstccd>rTj(#8?O}_$FkBQX95}wc}5L=!{xIT$6X&mo=_I+`&h&<B#j309B<u;zZv6A7*YBrx=L*sS}PM-$(`fQdTchh#!N&"
        "A$Y*2ywD&wFreD?mS3h;BfRVMv2%xRelAjIh}SyCQ^4AmyN%uUenv341WvOA9e}S}?Vjp!Mo0>9(+AV!OEZ{uO@AcNu@ZnL}"
        "^YGce=8d%A)RCyi`8YiHzW1w|2mK~u`tSW_@xxK`%{QY#H7Mlp|6Pd<^3M1q~cB&q|*S@`eJrhJ)_<x&)FTF$-uoH+h-kfX0"
        "0Mc=AN+m+4IXZ38Dt)Z|r4gEkG{V!E={JTrpdd<n+x0_i%?LgU6gw9unZny;Ph>n6zC8n)qq^!syzz|KeD&?V^CpSKMiEE!t"
        "aP0bec3g4Nc239o^H!EkTWLCGpz(+m{eT8}r-X*XI#!=lu=RBhyDn9+^OBP-Z+K{*aZrD#l%}UksXJuCwcSWgOFr2fi^*D7N"
        "I_dZMQ!O6wI?HKOGet3gt|Kxd214RtI|nr$|bTQlW<Q4^KEg2x-$hqpVpj3VnaH?wgkf5DP*oHAa_GPxh+x(TO`=FX|ZqjH{"
        "H^ZyS|w8)p<fDPoOJ_q@_8;H{}xKP9?yRB>XyIaR#bB2{nhc82hr2wWUzBK9gX39O3RP0$lL~xbHXXiYiOv;LFc&@P%WXyfV"
        "SFZ=B}j3lHwWnW!g4L>?~0J?Qg8)axP-17hqV@^3-Z?Q=u7i_8)JJD>0~-r?ZO>p60>nel7YbWfJxJ#QDX2Daa*Wy{qXI?k5"
        "Ra>j+qSAfpnu<Un!RZ5?X&hu_|UiGl+aye_Kv}~BQP_a*kvR96F$Sjl)YKHQt*t>{bw=39p!^Yuz4tCtKvE`bJz85QLnX=J3"
        "ZNmEv57y0jIJU|u9o7+Gk08L4$d|35EVM@xX^j^bg~%h%k9nK@SL--(*G>CbJ#81Naqc&u8Y)6FC}q`|TH0o-XgOQX+6gBe7"
        "aOqeP-5^mpBYf2^QlmDD}^`S{<qR$<#Cut&FIH;%=d&auRM~hRtf4M6GeS8atHFzjhGmo9uwE!zrfFUkN3FD?pupF^}QvGoh"
        "o6+Gqr3vS&i>RDTkh}Llgg3R7HP@joDvjP0oL1dG2G>6@;KG$s|~kLZ~5w40|@&l30pjzfNZ4f5pB+hrPqWwfC-z<39)Kne7"
        "(>^`eeAS}v60eW8xBp#qehk%ABTp}RF4escxmcUxIESu3nzRi6$;k3{e$mvk;d)0;=a;us=ol8GzJd?@G1-q+T$>(wd-E*NP"
        "$>%cU;2*qF?+Rb`o{RKjXw#KUz{;&JqUd4fT8wJaP{^u-oOjy})#!kh!28GY>y{Qy3a|$;U6YBPt@TLmlJFzj4?KhUO<5m?r"
        "Z&tATricCaob10>PusMWk|8yTjTyq{f6Wv{urq~VcMSS|Bc&rY!d!_2JCcPm-T9Un0?U&H(Z9eN$^5cVA)_bAkwS<ol_$*6g"
        "t+3+_8Tyb*ommfB*2=0yxaeK9ZOFb*nPK_JvXX2bZ;puj+vNWHlNUnG#0uO2zJF0?uaAQkwl0qjUY!F3oVI+niG)L=^wazEb"
        "2)Sk%tp;5BmHN^}5J|ju^X${96%q`@^l<MdlDc`-k^={_X+J-0EQ9te(+tI2gQWrRQv^P$FGDUW{v}4CgK-WupqpMpe`vvQo"
        "RxjA>X)Onn?F%Tj4LWE6Z-+osBJY|h8IO@Y}bL+6zX4KnJFm$G8QO2;`Hd#^SzezTf^7p-_-s$<n@7X|B+$y^qJZM2xm-A0x"
        "jucqmQh2~>U3fJW!ZBvr9E}z0qDft_Uu=csIws<IAUyi4vo`$ZaTz~JbxL8EyJTJX<n!_*pIC{HXXfo4t&VYM+KDwboBz*<Q"
        "eNwDDoh(|th?LqGvRB3ne#L%Eg2d(+!mFYQu!j>;9z{e&0s)p-9xsa{(4Bz6U)nonK;_dR9WYSTuR<~?N8&3YVP!g@Rq>?P="
        "21Vqn5w=CY+YrP_q*vmJRq(;e+lbnFL312Mh@I;V)%tpww*Fz*ZoIo3jYRY>ffS_{Y&%_{~k-!-_W|~NoH#nF}-9FJM8gncI"
        "1j<_y}U#;GooNLq4DsF4Jfcy)Ts0Ib~trt<~(k+f4sUR=TDQgj>Htba@oH>+(?g6v+CdLgupnP{rS1um55*MeEZDu!oZD%6}"
        ";4(=Yf)XsY^i-s2~{%Zb}9Jaw-b-%CzfW}2|>P$2UrP}m+TJmZQx(=iR^;NF_Y-a9MV`bIT9vwrPiqIag6)|oo04%jhnw@~C"
        "&V;CzTe|-)i_OBCWdy+8g0wU~RV&Cm$?7vgT!CQ+tbaM#@->l={TTOJ#lwlsqC#5-_d1b)_yOMa)5<*x-3`H9il#P}0WZ7c`"
        "yMqNU&p>w^^Iaj#cSf_o5y=8u7?G991ll8c-24RL?jWKn<{@oMz&uz$sAC?%)_LTui9^+s$odHb`}_xHcWN2GSxNmq86mC^9"
        "xsg%N_s=A@r2sLnePbYiSihNDl<r|Dk8>|LHWj}2kIV+dQwE>;p0)?gFa70y)N=FAjU2te+;5-pF6r;WRCGm-sAXdUiQD%K*"
        "vcLEvM9Uo-Ltw%1Y;1C+6WSG`@WFBXV?u3QWUFmY%TFIa7~kM;Qz3K`d~FP`Oh@+i5eaPnKcu6<`{aq4!GB`&1|g@>y}lPRB"
        "(TBj5Beexs3tZ#B~~Wuo<BJvB#dJZ}0L3oVbM>?}atRmjR`>u5SrLd&^2RBd@EJ7kzf&6u{Bk@u-sP#R8*JzFSq2{$K`X36K"
        "JcP@#GMPyF%D?Z`b>pdL2+|1_J%UOH6gmq^vD7w<o`lLeUkFvi=@ZbzBj}jWi#MSvXA~~vFHL>-n%(o@5(3v7+{rKNrFLb2w"
        "m_3G|>IAfd8q{7Hnm#S+e!bACUhR{h8ITa>iY3$&P0EsN^t~mRhD=C1i;-+BWZCXj;@b0z<6lj3^hN{w?o=@NTm_p?HexG%o"
        "buwYP?Go<%E+&wi1;ef#ILZV@T;7w&0w}Elb!Y`w%Nt(wnq_9j|am*2}S)yf@iLIP(}Bwo9-E-;I+H=c0K(smeVn7A>0un_="
        "IPzE~L135%Ph2!EapW)3AEdO!sUps;)(Zl!vgWQTD*kryu|3BaXhll0#Q&glF2pH`X&aU5@X0H;(N&sQPo+baOS^Z`BAEE1N"
        "D?u<3F+2i~gVz};HfPHO2qQzB@Ou4x-l<zFSDJXr9(3@T42uCYL9o+azbWZShywqI>z=ar@Gy3!;xZS~F=@J^TFowCz?u9S_"
        "FTDmS+Xusg0Vvi1$-`BI%-zZWhc!P#GV)?r1%dDBIVC^{%ivDbhJM++us)g)G|E2KC(GO}d4k;)dEn?rB>)3I<mR+|h8GFOU"
        "wkr+7wev<DBd^&QyHv@>GYWjq+2}cMWZfAX8m|Uvw}F7NBtk5SLX$7uh>@`B1VYSloV|MPfxNe(o)i&z_;{4}pwAOguZuh^h"
        "_Q>vABw2k=az04nPYs)9S+}E$N1%Xyi+DRr~DZOc6z4VbWGQv8!AT9S46S55LI6x>i%q2OgS0;Mk5X5cAh8+;J=jyP`g{t@c"
        "C*MA9u2-B^y=0Qdm?{pB%$BDZS5E(=}mc>>H)*dbgU9E7f$J($M-sHES;{Ce|88dSwDypB`<8l;ub5v`*RRz0ioczW|-D0R5"
        "N-$$$*yh?=nKI6|EnLSu}enp7eT$vk)aRdLaX%t?O5r`&q)d9Hr)EZe_X!RD9C7<$D<*M%z9&3MROn@slF95U7}B7IF3*)93"
        "RHD?mjoJny@CKbC3c=lK*YRe;K=^_%A<dD#uMbeTi5|(5Wy)2cK)tN#w8D*~&O}|D67W}@%+I|`O{$e!!Md(KhDeB2((b_`N"
        "R^=k?Q)1p^qI{@=BUg`e_S)1Vxdty>J;JlEcW~tLTKcEV^j)-2x><^O*hIK_KFOvavP{Wj>ypXVCXrH_NTV}`iG~cOo736qj"
        "AD~36MpmYBRPJLGVlE4Z9e3Ow4ZN7)vKq(r=fGkN!K|&gD;lRe$GV2PAU4~Y#!6k7n(#VdStAa@UZxVLnv8Q^!gi$rlRW05<"
        "Dt<pI^b!BTa<q5=l@kdSK_&XWZe??Me>5S;oP;ZXpY&-G2x?>%y_E5M@syW0&gLbF-Rb?=-RNx}8J!s@QeI!}!g`bWGZ4pK!"
        "AASqB?VRT1V4Bfd6`_}UDD?NJ0;BZ%^ZQ?xOf9XBf3b)#JPTEAfLoHfyTu9VJmHX-x7ea1@HMLWGOxM-bqQn^=&VW>#(k@nl"
        "f=mzzI4Z^(Aud(8EIjg2zs0J4y>&-_!pg`HLM>(KD<C6=|O072wQ-3nsFL~H`*~Xr0c6Q%zu;+$HxcmY1UVjk%nv;(6cG{*Z"
        ">3Y73=3@?|ol+sl2((8NV2woU(+S@@vLc=!RV3%GU*O|ke)z!MS5Z%jh&+5e%6rh~fvDF-9u~ydMdXh~)a`Riw~NdX-g*BuP"
        "P{hAiMt(ioGqhsvP^h;<`2TwpDLkjG*8H;l6A`|>L^4%qG0It)oi=9p6oS=BsU}o{!veuB6!>!La-y0Q2TsR7ROTDEfX%sRs"
        ")^iXr%Q8J3TL0*mzotb1;{nk|zjo{5377^z@(i;5$)4r6C%(A%-MNIFB0^5?K``l+8qW=CkRIRqVX8nzAiY<oz-<!&>s&i%@"
        "w@BrnTlo->v-YY}g}b4y$>B6E@-{lj~lc%_fyH(F>vt)%^|oQ`R&a9FYOw1ueZV8Kf+z!}ASR|EkSF)V6Rq8cp4wM|9KSq~e"
        "h>v8VXp&8Jk@cW|ntABTC$nW$A01_bs$RDH$nLqwuK?oESLZHz9N;4xjR#LIw#Qf4gf<18*b}586(wa6c=AKd-2J0WmHF)xk"
        "UJhNevGbCff%9ebKVN}rI2Xx~iYNT{q%@YG(geXLFwl~~0!KO?X981oS)6Z5XPYBNEN6Yh*?(;xnqD0xg9=*CmeM|Jr0Y2=E"
        "$3X6?=fT8WF*iQPp~}(W51MDr|hgg<3ZM)C#+LhPciCY87rQ((sHVlwy6dp$`c9GCO>fV>U+Ps%J?@HbNFrp?b8-I&${V4Yo"
        "UF*6vJ4NVC&Fu*v7^)RtBDP(KB1Z#?xv#Cq1k_R>R}E1%e-Da78R3o(RD=J<t({VbFnoNJ;Z?E#r4<=zr10+S6rpU$hH9$N&"
        "A?W=h#OU4hnrxa?K@ud7pmv0sO}SAnWKk0nn#SU*+Cijy{!eL2W_3egYf(0a{+zj1&y99fr6$OzK-{Lfl{<5wxhO;XlOxY%;"
        "JiLGx`(K(@|cdCS*Nh{uS4!WmH=sj<tYr2fCSv#I_3EF-MF*PYXX<f*?vJfIGvk0&Sq3Y8h?^B}~)}iznSm25xwjq~@@=U_r"
        "87#EM5#>l{$JBv8>pd3rq=?AF&!e;leV&MVUF2awj9o<jP(<B6w{*M69OCDE!1eE+<@l}T?7dUP#<K?6r|g2CV%wyFb!RL>H"
        "kEF;M99KW_vB(8%4N%yMz&pFLRv!%F^(i6teM1mvI!`SV}UJ&!17d*8Z#*9^=D+|Q@6)V?-@5;Ge%m@so5~4!?RP*d}A0vw#"
        "R8XUdHBUE7`fvLsRZTmMCIKD~Tb*lfgV|f^fyv$8+%AjqJHoOVw^Ux_&k4el4;A8LA--8EXnz;7lOFl*i@oyeTdckvYjvd5>"
        "pqF6Yo4H$5}=4@~^c2m3CR(tojx#Hs+H+$_MAOlVa)fu49|y*f1gDx910*>Jj)b(3!FTjfHAkD^y8c%w@F4Ga6^=!RwJhUF;"
        "xWWpO}*`Ny9paO;8`oO0`J5bEF>s9o<T1MSoCCQb^gt}7E4%<*})}q^DK;{o9T6K@)8vNeJH@W?tSzi72DPFjDlId&D@a${P"
        "aNy!Gww>J1(4lQ?KC+d*!^8CM8>H{49gMZt@NCT@_PS%(s9MN6N$evzc8@wk2gevaJIb2lwKN?xvf@|?72_&A`*oC$YpB|9L"
        ")xh&X?Z@mtp#MQO+_~-rRK05>kfl(I4Se0h+mRU`szF~mSv&dD5to&kdA|1hIWlUF!Sn%Km86r<@<d1x36&E%5ui<Hqdt7LE"
        "Cf%t&?^(PT0^77oqCQrun#yo{M#KPJ38$%qUp744-de{fT<!TNV;rlg#|`Xy&`Z2y})s-x?}-4Xa19S#?q`WD)f|@22HKHGS"
        "W3(>_y0%cPU8^A174tNP`r226s_x<4CSH)z5<R*Je$DI7vK9rLi}Of{=dS0e8%LgAGPwg>)Zk^a)!1@3U+YlXvVuad(49MnS"
        "^WZeZUJ)z;iTeX7!X799-zF8+Nr~Cm*1?}fNw48Uc;ewqF7o0R4FU7LeN<jHS9=Cm+Kz9uD?J)$pf`w<XazOk0j|<&lEObW*"
        "o}m6`d_Z+PfsO<=pWXLoyT_uQ6cKs2d6f2`F9K1oi##ldv5UyRhN#=;o^BVJWB7glu6%f!r|#CV`<9(Gr_}UbtfKFtjn*@2+"
        "NRvXV(@z{uA6FP<Czjx9g{HniWBd&4T&>=Vr2-nIxQXB+wmSA#&>cDs}A<iv}*;aYch#jn!t+P^?dW4lbpYI5c5DD3U3x!Eg"
        "1wlBZ(*rrgTXH4o3vtYqd=7>|}h~I#S)41bY^-(3V1UeK8SLaqPUclF`@gxVIFe?p34c)u0$w30KnMOoGc(2s5S8erSlUy(3"
        "J#AeI-3%q{#)YPLRC%is&;Ldn^xGden-^I+L3r*yYU$Y_*y7|7WuBd=9LVOIfCuS6)(HH=6xkIJ!Z)uA1dp&FE<9#RNvymUm"
        "#hSL?Sea1@5bTyh$4N{+)!Pl2E^pb_)ms||LTp^SZ@4sbb-|Z?kUoNNXqLYq`bu2w;Wyv#EYWF(`^~4fy&k)z%AIP<tBkZ=N"
        "FlLEnN&b_pE{+z*?h(Y&Y88U<`ol(AC#`Jsi`TwF;jqNtK+ia$Aa!L9Up56|-cp8PNQ2I&!!%lge$<3)P=m~;C$Kz{sG4L#o"
        "pCHQMUZUI;8TA5K+UOF?>#M)eES=ocAvKhnV<^4`0iDr8&aYf$YJe-llIvLBrRzyD1975pB8P8imc_SL^|gaQx%G7b14%4fo"
        "z{v$c&MBl_&<JY`wFA(OY#4eA7YiIV)DbX7EWc`0_9g6kr?6r^BB`K3$G}ScSAlF9>qKCV9LhNNAuH+mI+6u=u?;^@GJ&H!I"
        "K&>(C8p(GDtv%t*D*jMS^cxT)lR)?}{|{g4cKrwo0soYf}`j9)JoG*;J43EdZ~u?!cY>nldnS1dGuRSguO@D&M%Wb<u-)Eu<"
        "2ex@Ghb{q3c!g$ggEc`6x?+$DHmwHf-am+#7;!GAeqFLyQC8jo;P;&~2=3Ek_U%c0?s3%249&R3`J?M)-)axR188LQwv=DXs"
        "+|%tMa}0kr!Sx?ba^PkaJ8#(Oz35==vnD#G40KLuX`e1f-6t0&{+_qGIPm5Y4&1HBJ7c2r84G3hh1d$8WL1sfpH0S_KfB8lm"
        "QbSVQfWKb`TM_*_aq3VH}fmQ33Nu0WQ`#q<KI)9^w(%I=KcQjBFmBqsmLMRl}?~DU1%oMb)kZ;^Cft;s?hfvk@aeX>;(0Qn)"
        "IbPEOaIkVo4&zluV2{6Z`UVagm73DSpbk_)fU#K53!noP$<>ne=oyn%+W`V;XduG?+#;lx;N&e#D9ae~FnI?Vt*UuUL4??f2"
        "un|95iX4YjgYPU)~rcpKd@RZh!HIoeTwLoW&AZ!P1%9VZ8Fdf0cnntgA2IB>@<bb;UdRt@{#sb|N{2Kv8Y7rgbF_gV;b#|mr"
        "k&plQT3pXwtXS+L>5qk<ti$Yi@jfM}e!Y|(w$M6y1eLkRSrw7HD9OoVlD^FNhcHAlKy$YXJ2<-jM^^#Vm3r$6hqY~8KRE)k{"
        "%)`Z$Zc|d&SBS)?A+j!!@X7>&ov{R!MUz!mz=u3ozNgRK+sxrNYuR_VlAh<wgoaaoFHC<{i+oUrVUw25^Of{mXeNJcI>F8;)"
        "ZQ}WeP)tY<OpLh-xY#t#E5)Ajj~U2e~bnt7`G_da&<8~ZdI`PwF)+#DML4$CuCy#g8_ebwqvtS$N*X=_`Rzs?$i<DNhR2o#1"
        "ocC0&GzvEy>0>R3en`YP?DegKE@1BdQ_2aLD3+uBrwM!sXANl=Kz~e^%U^D?DFiow=-?u(RiOBm3?wX6;!cZ5Jvrk4n)G8PN"
        "`z(GDBY_$?8J&7`j>BE%KLisM$nwx)8snkRLS5n>4!EEbeL+3zluFiyH*tKhlpFJbmuVmwh2PLMm9`Q}(MJ<>1yev5iiMC9S"
        "+QQL#Q2t>UuGM5o!mq!axx6eJ@E;7gX5pQ$-$Ir0)QU&AJDg{5(*2ywD&zG>_j85?PQ}^U!8Y*DttrhIMQ^$cjjY0#o{*#SZ"
        "O#!SfoX>zq^UnjZkH1BnBacXX2EM1a{QmEw9C<8sWfJU6A+aohd_yb+asP$V@W-&lhyDKZ;tZL@xbumzq!3n`K(sT8)-x4!&"
        "$@AKHDDSp6-uWyBXWv6a>-~)7Xm;3Td?{5rW=kp%&VQ^A`yA0`MV#!%)O6a;rst^kGFn$hZn#9EPWFW24?LnJECXF5d)2fON"
        "2}+e^5|yz)0EFJWQiSXnk^&{bm$>2BCS3|BbkR<5KlXDIL?{*kQ!F%^;Nc>IbE)c*e<^GftY08F25G;M$odSQQ+2vw~gMD%g"
        "6doGn)?7<{FQtyfnHo#FS~tY_299(vD}(K}^j`FIH-&M;!!X}t3BRqp=$ZNB{vf5+vIE^+k-*TnVs|HIkCTPThGD{S%q1xv!"
        "$sEGX%8)QM$<%V%)=a4vNa~xMkIo8oKp@Eait3uTyN7<2sX;3a?vlR9!ko6U#8Yo6JXhzegXaBtx_S~sv&#iKH-Kxg-Mjg`r"
        "MMBn|tY3|O#6n_ImLPP4Y_WtIVo5h;Juq`==FL&|-l}2W?OOUSm>GJ(Mf*7?i;r26dW!@r0q1rVmN6xY?n2aqI@H5{+W-~$J"
        ";f|)FCwZrgU4*4Bs3+lai*3f$I8%+NQ489-8Y-r^179gm+W+&cVpaKAOsTG8w*)z3n#ohlBBvQA}hm~R~ATYV;05j8cN1o6t"
        "rp44cW+ECneY!EgXD=d*TRoL=x;tBC08!?Dhh5n{=r9)Iwuce}JGJRj}k)2ixy$WcbojHeFrD@at8qJ)@*$(u83s9o<kNQMJ"
        "(oyAp)&6;u&NP-U#}@d;}jVdV*IIO!Hjf4isMY&==b;{C4s&At9-=FfnJkjf~+suBsQNG8A*$CKu80v$2Tvquu(j3eBhN^Z5"
        "10+;#=yXT^w6cKqic@+1c&jV4fi#$q*vCE@{sN3hBZWoy&y!W%49DAvs{jaTN?;A}*5Vr4H9X&G^Hcpme-=2fUmqE!$A*)Zh"
        "1plnk;Z$s6_dQV)s)9%^k0dMqE11Im6WZ|q%#xCHEJaDYK0E!-CS>p70a8mdiM3`B;z%XXo<v${EM|2CR%sZjsQ-jD?5o)SN"
        "g(#^&wjw)@gqL?^#|Pj^d5J9c8!slCA3YH;@GA}Kd2Y7zgC{CV8fYe;Z2^TQ%2UhLZTXzg(ekZASUuK^K(98_}O~;&bnE8q>"
        "K`u4nuDt8>dQXnJz)qlYzV^kD~5;A-l)Fk#4%OM(`_Md&-WkuK=~zfXZt?Ga$QPPCcliWT=?tr^{%ab+hc04MlH03U4u*K`F"
        "+~MM9vl=hkw@Z`88$x|^N1@4ubjFsWtDX`@iGrtgzcwNt^sa~^u8ZM2>?2wuuf`%4IN1QO|v#n@}1bkKr+Krb}6F|_IV<Pj{"
        "#{?~Z<)Lt|Ze?>{;moSEY33Jf@%Zl8;Wwk7tV?%A?c+Fux<^v2}Qk1=m?g#emT1v+Zn1>4~+>j<@c=!)V{K8l6%@E2`RUJia"
        "eZ8K8w_O~2x12+FD;R#ojiNgVRiA`nZ!!8!W|CItFuy#CsD_N+9jwIhA)h@E^Xb$bFMF=nvGq~~oo5X~L#oy(3u~v#kq_jf9"
        "8n9+tmHnq@X_xptR7McLfn4<s~Fax8n!Us7AG_W>^ff~JkOMUd4ew3dA*4}*PM*JWM%z~4dbR<lwK8iEm{H`2?W{W2(?EM<c"
        "MLRJ(h*;D50EK(p8Lh)P$r*LFU>57W%y~?a@M`$Us}7kQubV6+=<K28BP%XjqQkCqvQW_wFpB_c=G?cNVkjMmY!W*0A*rr||"
        "#VaH53L5fyr${~#raAV(StZAmP!#|wwY3mmZoSELKU$cm@jLU7PC<6`}33oSDhs0U=f^Xa_r)frYDM^JgJ@OA!dpLy0O0-P}"
        "{bVU>9NfdrYlq-ukcfsd=zePPMBJ%L^sO~|3YDB#*@~9!kE{_(XZl624U1W~&A+K@paufS+x!HTi!IoD|9Jo<O=UEdQXPn6U"
        "Gm#9)Q1s`~`+PM$=gZM~b1@E;31v0@MHS<SB0Xmw+R!iKN&Q<IB>#;y%7t8;IQq{f<k0agq*Uhd^^zDCIFbpm#v|8-vZ~+-R"
        "%8XBi~M(JW50wxE#P0A%%i8P={aY@y-O~X*Qh%4Xg%d*<FiI8_bSm2C@E@{6H}KY{2R+wilx&c4<|q6Grr3WIwmTGMlI$0l|"
        "r}p(qSDv7aN5VIK8(R_cjMvtFurK<X{>|6MQvy-K?i=ssuxSg5XW3?#oBrzX(--J}Pe>mf?Js9x>5=&dt&jc9h;iG{b5kLr6"
        "JXgn4rz2ktK8_&bZ)f47lsx0d34sfP9o9-$k(d9w!NkcNugTGpSo;eD>2t_xLkJXcHo;c^1)5rmf~qv|O^J!C>Yq9Lz0pQ5$"
        "J;(Gi)D2$kgJos-Y3I8v+qW+d;*}*hre~rrYzrh;+82kG+ieokhdFkFaDO#bzII5%lLM=VBRg?}(koW6YK51psl{!XWTOpL)"
        "7k5bL`{pt>U#+M6B`008m3S|dGH^kU@1lvWvnqzZVP)5~1|c&~KU$1xNQ!b$OHrSW+-@!NY|(sO9ZIq*pD0Z#7vFmI&oZy>e"
        "s7j*ANU)ru4DI2H(RbaX`eLHHtC^uUnvy_ElB$dkq)WI*dQUZrI_>$`DCumBX@l<Icp>ow`zrKN5z1i==uzj8q=uWtD|<m4z"
        ";&P@O&PAeFbALy9J-<`eR0Fjwq?x<Il`ileBCRDb0DLEh!+Sxqy`A1*ERbM&nZoRuigW70N+1`JKfiEz2ThX^!yusY?pTTv0"
        "&siacb4C1{2UXnM-Xk|Rd6-a<itG#$6G_N<HblSW#m%UFHdO6>tNbqAb+@29F)OUjaLlA9NivNVg7Wof^=GDumGOXkX4>h?K"
        "UdekO-@4CZU7C&XWpZW9qCR`d)R%Vd6G@bY*nItXEA)+pgpz?S@_xPW^VeS+b+T(>x_9L&I<mp#V@$@T`oO<z3?-MWTNfD8U"
        "k4JS6`aBTzy2zu37`r?=h`N35>2{Gh!goG-je9>m&x;@JWb-#F*>>5=*y{$iT(Ys{)h1det6B0?1uCBw*{~Y@78UhJtu#O7L"
        "hY5H8!kcWH3->DelZZGdXi*G01D&dtnW-`<?>K&Ub!EL{gz*I=7kBSug=oEeI;>K$;2+rCT>X<$@S@&oe9(|`U;gfkCU19Ri"
        "bhN(NrlpbL}*TUOC8}PcL!p2j{r{!338-I?o$Fy1?3}DrtVkfuw&ClKy<uzG4~<T4_FF!?IgVk-zk(*F;QB3Jc3(adcPk>?@"
        "}@JabrF6e14|-~Z$tUjDn2On+||)q7Nw?^k0OD?-{`gsM|c!@e>a4;oOk<WS->py-m)_FNsSp3$=FdM!Jydgz`tuwhcqhG_@"
        "urrd0pDre<{o2I91H0(3bxL;50UJd0tjYzvCXoj_@hGi6ab5Z*ivFX(+w!C6v!zm3bo-L*Ru%7DuYAW|?g{Cq7&Cs$*{=1FY"
        "gtjl6oDFfvdz6HEQVI8DkiAky>gs%wR%a957)N@|+%CiZV}Va7O`eY_{7V=^{t{>CU$ZtZh!us8V~hO~w&=$>GSnfC*&O8h`"
        "`0M*I+1i03eE3&W-2iCXQLZavh<XUu{Uh&y0HXZUpCslMeMq{Lh#A$zNn+~d>I?h>gajiO~;H!uoD@4!6tZL`paY$UGZqV*@"
        "6dUL8qMDE;WJWi3C{_3Dn0CZcO2o_iudR^XeCT%)VEf*nhp2@mntT-Ey$|s*AQsozSFF-*?{z!Y|Yn{c3{TsYFySBG8sjs3%"
        "*<*zsrRWUX0*v`a2z0r`Uo#h^?mtMz9D`8|jgLxr@y<fdcROx<3i&@iiQx{}tDHWnYyA@40h>b;+>Bkz?6-o<{8O@C&Ps#lF"
        "<z~4YsCzKESe}+Hn$ltKge`)(AXni_lJ|oJ36t-QfWdH33N(Qsh4rtMi=!AcVzp13UUy6QMLs6d$^=1u)-eL;7i-mG!*?<ID"
        "f1zM+Av6x_)gbSdqU@6i-$OXK@f8c%PMUtx{|XL#_x(uym)zgHYe0%-Kq~}J3;mWCj$|RDD6%Sph1M7rTEYo&#S!TC`(39JS"
        "N5lC&L!$e5s`<NM{y7OJP`G|$fJfByF5CGx_xfxc9A*6f9LzmT<K@`%PzLQ;$h=S9qT7#w9Tq$ozl^Fu>sqN0!^QP!Wo1zO6"
        "{0d=ya{<E4)7`N3=-$l!R3JJ*DCZwnh+XiKDbNj{`3+=hPd^`N1!~AxywGKlv81_H+WRF=VdJK|f|7r>y{OzYar(26xRO%&~"
        "t>X82!{Z;dD3nI?Fj1{>puDv!Z?b{PYw+;p9G(mPW_`(z#F{vve#hryT@*?<g5Uy+c#AnVFO+Ltf*W~uv12(L&Y(3QlKB{4j"
        "q2qjW4HU<)TcsPG^Cx@@su;WHGC7b+B$*jVgZh5}~Ri94SM70C?7=|R+w&^hp7qIpAQg+;`5(2NCmu-w+cL@z{cHgOF&zp6O"
        "-)&&zbq}4h4mzi5sNSi=*e}I6WJ2vL6*fqPuYjW7JRuNhn{v}OQG&5A3&Wrs-Jnz`={1e21fNy?kokUh`939*b~({?@kCU`v"
        "A~i<kSl`_S1RF-1Oly5gu3Giv?LI#&v@k4;YYu^#mK2844kc?cf!fQxh8a-`6OCXkQ?JEiu@0_(!NY%Q2;9>A*?7^z~X|hU="
        "I8D*y6rSQGOud=2&7XvxzV#6D*14Lw@ndjpJP9CwzpdSA}{YkJZn(@SgV2cdkP4z-^yYGk#|YyKdET^xb;)->hTBK_liNsqp"
        "#!b!r$@pz}$vj4TrTF1seow465My--i>UK^SL9f|=n^GYKKGAHuEpSiUDyYFA;+dugxyI)&Q&#amL=M1z@sp!5~O<Yq35shi"
        "WL9l5=hpbacQHzq8>I{PIDJ*m*6X1#`z#U6uZ5k032}D&T64RJML9bstn~1E4CE68+b(;dmHl^SZt>`GkGNz_vOo4ur99eI^"
        "&>&SZs6;hfK=Y9@HauO4xkHY=$3Rqll8}`XS)E8+QyS7PC5kQu#(o{T{`&!dcG!Ssv<T<80_ScyI$yzk8w;Nbd9RF+>S)3nQ"
        "b}J`C_E>XgT-h!$%Jgk=;|aw-7%Pb224YG!m49Pt;r;=KAVKaX()Ph7>BhucFFL)+Q8t;O+xmkzlo*)d#U;~MAak^*N{SNLn"
        "3jFNkrGC2&KG!Tbdw8iV!FSITHzX#0!3-3th3o_=Q`OQLZ+k-)P0s?xJ+96UVAQJ`-KklOiH>gGX%-`cot7b&<J<7`ur4Pek"
        "25H*~wm9OEDP0T*t2Ief#-p6fMq%vjklX{75pE3H#ytUm5W(VB*Bvlip9QShwtd;Iy|k_nxp$5etpR#A_PAXfwd)^LJdaYVV"
        "3De2B<|CKfDe!hZl{qlk^+3x=QT|#YfJXRV=@~Tt{dvehXD}_$g`VJ+Q%1nyG|09_xUn17HfO&=h=9fee>&YU}7R;JwT(qAo"
        "rRRJF>rPqeIp09(U;)OV`^_li14`j7pFbnSU#8=KyXWs%t@4@)t4d{_EtZJdMI_Yb6KYHp7l6nE&xb$%4xjKgFTJ;eqxWjre"
        "5nG%Kn^7%5{!d+Xor$8j^(5D7N8%>!L}_I`}RC4cI7ejS~**<)w1_?JqK>pa^Pkad#_iq?UIANw>|8??PT-orF5Lt&@x#<<*"
        "q!;BRQD1YLR%A!rNp2CZr$JU>ei2>Qprw{GI3fwdi~nAvhD>tozJDd9}=2f}~fEX2`&zb-5%hNg%E|h>)@XLLBo6cYK|A&l5"
        "yD7ZB|UC!jQr)Jhp|{``A$el7mww;%uh|M&~ursH%S%b(WMf4Yn<7aAzukWQd8oODeXl9(@HP525+WDztM2D36RfMo^q(MSC"
        "URLTF1X!(;o;f^G{GM?1RRN_@BbAJ3DH8fok<eh1(dD=?%gpT$J6FswKc+Zz`<lZtNOJ?g;JzK7Ls2?|>@u`K(7<r!xnJ*vJ"
        "kVf#R+%To3eagwY2@~zpE-H6wk#))`?9typR8hq~Fmq@7^Bd?mW2a}*K=&Cn-Dk=PD~~0lDgo7yUMOMpXXW@adXg4r66{D6f"
        "`t3x*B>k-3O=3whEsv=I3&GV<X$}sY~d`lM<es;DeO~I<S(Q3Y46)fwCAJjlc4u0gfWy2D$ot*vGJ^vj&s$RMr7zlO!p6(E8"
        "<yTiQuu4Ao5xjg2$%1OHFZ~4#}XN;z5ld_N6|#aEK!u0{i_t2b4nTZct@3q1B0GtS&;^ZxFJE{65F(K|NuvSRQwUBJruwjF}"
        "0nO(w`3Pk2R&@LZ60YtaqJX?#k@!Edc){Prs0P{{As>CcMt2MFPn2|{*HXn6{u<q5+7+ux+pe?as50O5B*f<HKz?~W(Hl}v~"
        "|nQ&K%5IFds$x)@rBxwKmXNssNMMUNfkK!Kme~YNsMdlh}>>~0nA?o&rTepkMF@DK+IeW8%-PbI%OzBBq8cafcD5*<hNNNm6"
        "(UL8^0b6>!l=Ww81uws*6E3tPD%4{}Bt8u?|3VwklDjUC|H0mSK*x2R=i2_)fA5WpdZpL^qPIcsy<;%FWBLp_KoVf@Bzo^)?"
        "@gja$`VPjfnB{>5+znuJF?;^u^roq|K$2QS;_OSv*A$Ju^mggH#R|@XRWh<MNYx&bM~C?+xz?8w{TsFn3Vb<Gxd9oJpSPd*1"
        "u$B@9Rt1^~xaQ7y2k(RY2OJWIWr9tU6J{>J#;72TDZiimhFPtGNKx+;mjk1r+y7Z7R}kpPBr11-N%Av2V=9y0HZJ_A=}n@>u"
        "?im$fGvv5c$57l<_R6BcF=H!qF2x$$C0EvY$QwEhIur1GFCR2XMOJJaO}AahIegI~VLGp}~?#9Is5bE%H~@7HqR<M}-CNfWz"
        "nRI=~JT=u<R%g$?!tUPR^`>dBemz#O=gJtZ0cOhNJ46HqFrS-Uxu@~G7o^{f3!b<yb16$wp3X`)vm#f(MUJbjh)-d?0m6a1Z"
        "mY?=h)?X-Y#FECHX-to*uUzb68%N58_FI@geNqRmGFII53VW554H_sLQllL!$FiZA@pqQ6?Y+5ddZmuGlMcF0+t_z)0Xwg(X"
        "7jrp1pC7Ys!S!!mrAlHi+8TQeOu1S9mo1ue`+Bc&MoHY@3r&Hr4EeUnfUq&$x8o!DNetKP}OW^`Qk`1MpCS}2TSzb;;2fvpH"
        ";cDSyC24Sy?a{mS|$_@q{_ziM2+On-_p8J?gd`w>z1xBXh-K<L0-dIn==3tIa%qqe;wHN!nodm1=q~sOdWIpm0STA-)7ctCI"
        "<<Ok$2dk~zLqf;<Y$!v(_VDWrA|vu%%&w=9eD&T_F3Fx?SIfH|0q>O2ApqquP8<v;6nwBd9IOAl3wq*1C2?L1LM{M>jF7H6V"
        "aZxLFZB^_lHx2cGqpCJO>n?bK9nUKm90xMGqtVtoTI$l%=6}G6D;f*G+CW+FuN=n+46m^!N>(`@dEl1a;N8hTatV2a%Ybl07"
        "Bi11$EhidSH!%<Wpcc)bjmY{`LjCcCNJd?iNo1}p6G=k$%0kKqb!f*e<hGVj(4nNLLoGB!r6fSAOfT##5`TAMb2{PG3Nn`FQ"
        "qry#&o5i6MA=~=)+JTrM5FA|QL;)+q(6gbyYw0339pVLZ%rBIQKQiK9Dj2$>tA0+QA;*?>vBcKyOi8S)x{H2pGHJ=8lnC~QT"
        "Zb!Mw8?79})y9neruz1VKu)W?CbdVTmNlok5njlybN7D_;w8JSih{`*0`TgZ@vD<8_(a4LNs_`D4g&`_zuxWo|S6i63$D`Vc"
        "!VH8S?SWz4kB7Mf0B{!A3oh2{@t<xvN#CEcvkPF9>WvE-Bk^>7ioF|*iJlXjd8Lpn4A<szVvG^M20lcuK(?E7d5PkdO*(0Mx"
        ">UtY|bqg5EBoxAQb>i1aaI#Vxp*DAKCDH$w6IjqCE(SfeN9K!}_7fpp}t4Xv%+s37eDGhq5(yLn|+77h?#jHA3O~;v9k(B9&"
        "N->P+iKt5>q%xgAUlak(7()HYOt(f7=!zrQ6-&4^o)o976)1D-@+<z1_y1{vXRo%1%BXFZt9at$CG5Ud%Wg@}?uM7gzdxV--"
        "(SG~PnOYf)<O6A3ie!UVDGg$cD`N5x+6N#BG-RTs<QIZG2syvQ<7u-z8g|PQO}-h^V$DV6T7d~u<0!~-DfIT^PC66KrX7j5{"
        "kRZgu}eFORnrHMcbz%sy2m~x*WnQ)5Xmu&>cycsM0E;e6WDx&TKS&iS)hXW#^S@wtuglt_i!)VcqjVExWEQVEg6e#MK3nFgJ"
        "-AwlHQ|V|d~F&);@)@*nsqgNK*We#*_rYYz5&IFIeuSD+p(#MZB)H1#38vC}Cmj}nHD>4q3e5+A}Ea}TztyYVaTV{yS8{H1f"
        "qu*MPYjwiyMLWn()bXO9p#78iOKYH7Z+nvlm@*{c=`)EIDVC%bc*>Pho+up8b_a#4jFS|vH{_d-dbYF1O{ro%%R;P-p52@NC"
        "vO0;#`ecIqY0Pp<dbujpy+)>a!o|I?V3m@Rb}5i8B)l$;sG4M=d?^GPlX&?DZ~a-Xqs3#*nEIuKi6UCg`e{8^i*Z<sZp0`m3"
        "{?X<BK!$NRi_eOl`MkXn};u+V5xQ0H5m*CIAfV<3n9oGO@JqsV83KSrC_Ebkod(Z*fvy<*px!3Cx&2m0yCtAs5%9jVXIiol@"
        ">hIqb7o@69}nHBfuLc46MRDNd&p##rw_jM-x~XO<Av+@_sD={s^YoL&U#N_eD_9rxDdaaSM`|=?X*NZ$sUs6$V?gToDBMQkd"
        ";fFkSlF?Xe<YpHq`gfGv($6>)?)Cylcty<;gU39E`Fxj8{p3)x3Z%&G_%-@Q_DAjMwVK@Ems3;IDT+I};+tII^?k7T;_9}|R"
        "--~29(U9dNn0A~~rspqii%$~1(4ao7NjLhx9oq7-Yy2$am%<YDpyU2VQ<hXrm$L%t=8UM(qOk5vi=eu=uoUbLeJ|0DV9-&nk"
        "MAjq|+Zaywg(`+#@v-!XnZ?i9X*%jhGg5|OScPez2+MFjwy`3i?WY>oq8=~`GYscu4TG;QV)LaYI!}8=CDihx)fD%u$nQ~N+"
        "i7OOGj5g~a$y)M7Oz<@cCggKghDrL7fDx1S1yJ=1yx&%g$uQ2z$J96^4dy8Rl<UUm8>{gjcb#V;`VIJ<I<##6Z)spuG#;-I~"
        "d@O7n6LpA)0uHoQTQXn!Nh{vmAP@lU=VapzApk9cPSmU9i!9+Dy+mJ^OA{vFDnXkykAAUX%>WoLGi)sTj+n^PH3Jixu==w9$"
        "XTLF-8~U1#ldOt@HZz=(Mu1Iu7KD~}lIIHjWVtd*|wMtaU`={~EYbHYmh^B#7+zmN^@Ey2E7i*C$BX|Gl+Y=l(DVqNdRJZ8l"
        "*ZpS=UA+$QB_B2g@F%1VTY<qt>TQAo!_J)h@(|Wp2=;%IUrTc=8eINMQd%c=nSL!(M@j7-~Zx@=M#$Geu`|NwS)to%}+LL_u"
        "?Jd-8(&F4yK;6z<);wpX<DiGq%2-M(6qLl=jVtzkN|k}6l?0(F2t^llALf{QQHOm8P3!|$bWs$U!ckcjlxQQ!a3qT)EzKH-A"
        ">m=%ipMy#v7Jr*>)8CnAUjWPVb|FmY(2S+XU}~1wi?shnIHb*Q}!I+&Qq^%X45MTVt#M>UKN8cx!L%NpYa!Ltbf_S&<iGpUa"
        "G;=mrcRiOfr|Jlf5ceERaO_lZdHHCV5FVS!>Ez@mwDr=QoqMB#Vq?g~Hg$Fs>JJCqbSB0t|_?92#Nd$j(3eb<)3g2>V()?tU"
        "Gsk5;k#c(u@8my!f^uNqCSk=Vv80$mD1t5TU^jUm21AB8WQq^f*^^|3<hJlUR&!kHo3d#9PhMT=^zHJzFEWF9g{2y;~_P?vP"
        "pqpK5zesHKan%J6n3_T{%Vp}$>r?5vWv@XL$g-oJ|C8YLOsbX=KD~3R?f|$8!=mu<}dMBnPg)r}A0u$(tpr}hFs)7=i<S@H3"
        "7TbCsx_%?+tMZuTS1`+!N|2;8>q#cj9D%|SM%uhAa_jSm@+1laE$O`@tFwr#%OtWkQM57}2P!c2RS;-T5^;?ru^=T0k{+mO)"
        "FRHYlpy4+DrJ^E;`g@n##E*;(;P`?O$q^33WDnr2(UzP;NroreI3a0q>Rke=1#u{eI4X@UFLQ}&Rt}_EOOjFwc~b~+l+taGt"
        "S-UXaD6&Honz_Z>vSz^d-$b`!*}8o@_cVR?&6NkEt&Q>zGF9PwB@b-O&PC&iLrL;HTx32g8O^lp_Xad7@Fw&mn4FifE~p^hz"
        "b;9_zSKn41;#=_%;ZQzq${4i;dO443*!QTMA*4yc5av}VL0+DoKexu~i+?Eh#5Pky+LAa5X#+Ji(jf~0{eG_WKW>W&h0eOk("
        "U)L6!C1o|Qf_C-%>dEMOMN@h-V3NcNE%(f*kQyVW&1esfsqt`~*cezqjNDV&kq3e7#J<t2;KIdTYqJyVCZW5J?n_hD;{JfWz"
        "6LlDeG-7e2^}<}bUZ|u0ML&HP{UV9zIOn1BTn&wnSD@=HMB7))vco=FCoHs1_-Q@ur2UMI&a-ZM&eza>*36C@UN*j4i@G}<!"
        ")7~0eMY9cV~MCw$F$xm%(=|tO04TOLf2DzP0OH?1y7pTB~=yOXkg%ijqX!U1}{z;es!O>i6mjqdoFfea<K1e6}xUUVHwNBHl"
        "*YEPcGaxbMoi>h=C(>X+L4dFpz?Npp?>)VhTF5@UJLB75^yKm}xkp@5dSQ9hAxUqKThIMbyLCL+-*9`5m;;_fniOiwt`l3Re"
        "uZrU;q~LdYwbBMc)`)lrm$-;E*SUaax6C<%K2*Ze|^oyF+JH6l3itaaZuV|u&u_K&`Yy~Bj9znJY;=d<NKkEodJI$lBdDVM0"
        "C>pE=_KU+`Kps0-?qFO;=yHZp|O4Y-Wo>bDC@`N^INxO~%AHL0#AH0pJ--LC{hH6NMYE(mMpNbGiG_kf@Z$a|Ie|i_^fJRgj"
        "77vz_(^151UpO;;Q3Ofme!gf?`4epV&+p;0?TN%z<=%Wuq9;%2Uxv662=&A>(;Q8(CyfAC8lj#{0__Q+N@j*5g4yn9BB~Mzb"
        ";b&fcWF`gW;`KP&iE39#6grdmg(*oX87WnRuLnT2dM%{s@RE}n@MzCDj~ik9(BbKQI{gBccy#7nN=Cj97i%C&P>8hp^U86ab"
        "QI$j*R;#j(b2<zr{AB3j^7R%2Z0b4d{j~WGpKXi9=LXlBigcDt4qr8>!Mg#2+Oz>7_$z<qfTj6;(aIucbHCn;;Uckm}^gmS^"
        "d+x>I=a+}BSK<akm>W@;nfgT6X)ye@M)A?GeKUk5pEpPF&I%x%WM@Hb3c8esPub!>cX5uS}^p-m+vLsE;LZZL=L=Nsrb-+-|"
        "vpNbJRnm!fUQ9atRA{IVlVeN6dXs<Som!TfD2y=(%xj7^*DnvKpoHXm{*P`yzQr53V)o(%BYZAsv+M!ZxBU<!>dNe}@k;qA{"
        "J5sfQG#O*-Qi!e&Vbi6B?7X}R#k?2-YodjIYH4p7%09Kw6qMYpC0#73-P1VcAjBU-h+pwr)m2g=Hro?VSZyYADpHuKOpqsn%"
        "q_{0YrQ=2zL$~LT&z1$!OG|S^jxf_eZorL*$Vbwoy+6b>sbF{1q0_jtUF#W=8$&Sz>?#&EI;L^^{khU(^afG?qlsKAMNMrX?"
        "VhmZM}tx^>$h&7Si`ZEo)CT(sH_n_A^zqpRT3j^jy&<yz7H1_PoECit#dGFq7M@Wu`wt>=au!IZzK2VHnO624Je*3=Dla7<;"
        "o=a?rqm4;HcS+B{*hw(f|H!RP1Ga<Yn!Gj8@@pU;8owLEdPlKofxY`a{8wl5ZSM=qy6K6-Ob{+wS-srmVne|evO;`{uJAMp9"
        "VeZ<HA_6l7m9ju#>49han_Bl~?8ZfUe!P`_!ZpKWCQ)f_+@i2Lr4^f)(7-{hjk{|hPTru}h5&0LGW9~+uI*n3QIN8Q9Y^Gp*"
        "B|&7X!iaXJQtBxpKJGyZvS(71KAq%*`_NY>;$M}Ae?UoTUjhCxFW>*wM|{rDrqp=eiM;XoOE|_fxVIFs`-4U7{$MU`6HeNW*"
        "U)*oVRCMsX%NTKXC^D6rIyvAZY9>uCX(jG67HHo+WZK#eW_H8SU7OyU5<Wq18cua7?!GswUm!&QT7xO>U@MGS0sPSk8i1K<N"
        "H7R6mOdk?J@(_Ru}qJR$?7l#5(f`SH}^lO%O-2I_*FGyW_PP<k-t@J|@po#7t!<in<(OqMA{aN`@tpB1;s-wit>$v83BV$g("
        "L&GsY5ah$GyW&MbejNGK$eDyaolssaj?OkEw(q&O6$+Cs(ivhCsII%3FnClO&#klm;x!kSK)E{WN$L}u6`M6f?wN;ImHh_r+"
        "gtDHuO`4P6(#&d3k1yAy93d3hIBXb5(OY?}Rj1kF(v~ZT+QB3-ZLJ`*lxngf717)2CidqaJxe4*6il1}bv4mB{361OD*U}qQ"
        "lT461iFi{Q;YBe-s1ix7DCFshXTSEfAjgw3GE*D*9`x0b<MpW*ugiRaoV&>U-$0Jrr)JzPa~pE)vx~g;qr)8g_;GTYa>!hoD"
        "cbZLJGFRsXlZ<0PxJl?n)i8G@|2b4Lyk%J=rJQT``py*G*i3XgkGwS>eG|ACWoZOS!Av(A#q_2X^V0xZ7Zd;qnOg(5|S3C5!"
        ";kXZfBur$21L@$XZrJ`tlOeRuqxBJfEcH`4p{Flee;nj3w!~*6Z+ZGBT$&idnTuq%J5Vd2t@8%d&+Yt7LMPxiW*e<}}il6;4"
        "h9m(+$cIidf3Vn~xSqoJ6N1H-iM7?CG}%q_{GH(S{IzMt-k9<;qlRE(*a|AbZ~3SFlrkDgOz22NWUzF5WDlXV!zji|?rs76X"
        "ewWEHp0LySW<=uHgnn0?KOkR{uurG$NniSMM8Z1LaRBSM#m#Q2GibZR#VNi`>FoUiao%B9mhoP@b%ymh(PI8ggj@X4!jP%%L"
        "&$(Ft?m{+RZWNU~lAh>>*Io2ZSZFz{ru~GL)yMR#I_jZfRMMBrr}wOv?&Ah}PwCiqxtcxK>u5b?7YT}MOhrYH9do-ATdxy)r"
        ";X!poSYK#^tm@j+5gr8_PxD?)`M=kk9b6z^qL7X>cJe8gErg^h2(|&50Yc=BGsKlj60DiuY%A@1<Ceg!mN>~%~6ck713vmVo"
        "~ud7M29jR1!p$DuP^d6k&!SS{`o~WAcMveolm1L82#-R8Intx?tjRA4Qe)Af*M5Vdzn!9W`PZv|#M9bK`G6m=a@or*ie@FVl"
        "N*9$n|W^qjWRaoQ#l@$$X`3}eN@2+uUE#x$Zt(^n`KIi-b1X;HI$u!t>J*Rb!SMf6?t(mG*d?coKieSA0FM;=Gj>7;x>iFQm"
        "aBuQKw^}@h!<l<ryrPfqu3bFniBCVNd8=bfHb+T?(H>uh=^siKLXlWrQ7p8HnE|HUqbJ$fG$B;7(bM*b>BtAl_ErB`C1d$v_"
        "NrG71txRN&BL+o997<0z<Mjn>^`^7kpU#Lo3s1^SwDGfVj$y;VVji<8M750+mjrkw<tj?+QrO>I%E^`G)Q5b7lIVwSJ}1MP`"
        "<u$21R^AD<jUB|>L+I;Vg5AcxDrK`k@S0jJCT`=I0Bssgx91q+Z)52N`=tzlnfKY{<oIikl!4S*`t|h_`h#lC&!aAGE*1%9`"
        "x0b<MpW*ugiRaoV&<O1?0H>zb<Z<xlQ@t=kF8i$`&oh+Cimg`CIz58)bJP`q2_v&epKzY$Z!icq!}86YbM_sk%uVI`LDgK#;"
        "02EMpdOR~Hl6n8HlIf{fLL6t|aB(p@eB73m^RUYUn+bA|Xf$yGYk6HBN&Q5=s|MN>Xt!Z>81xLwH%UzkX$ZaPEz;+f%zBcvu"
        "C)sWPRT}IU0SkW#cT3Fmkgn82lt;rBtS2LYb%gUtTgnp4to)j{-EdP_AaPW<_?7S=)lht4z%0l0p&9Y~0be^i9OFB+E={)76"
        "XTl{6ww69uEfOZF3Q9GmL_Jc5eprWoz#>dp%p(>tmn7}Bn7J7QRVIqvVqLcm?SKyLhz`|&7WJTx(w=fm>r3f=xrwzC_2~PGF"
        "^rXpLqA-IVW<>+Zz-Ct9M(>F*l~RUo8I-Z|ARXA-f*)1H7D)IDp~Q2la`ZqR-LfXc)%kJ3@szYw4AII8p%E9eC)ZpfX(mJ(s"
        "s(in&WoN8*<RDH&fhipk!DpTDG5g=jfD}uZQ34VBhsRcDz?Z_X!)V&sym`>1NF-C+eYe%0^2t&&xoa`Y5qcca!AHM&ZsR)}1"
        "1D_7feML|0{@G$*j3UdNa%fdxemu&Cq_Ru)WWRcSbd1_dE*1>FaRZ;nYqMZPekn(bB)YKbB-KLA5YAjNregdU-CgGqd!>$}x"
        "l`-iLi!xXNJyWRQlmv4#6NNH}gAF<MU+>d6kgrWgSPNY<rdFqGCMB=aQFTgxvN7wH{GoVH_SjLl|wXx%hi}BZ-LL;~5#8O(H"
        "+`#Gsy_1qC!?~D73&o<TzAuZe3tl?U))DHSK|p0NLG|&>aK@oq<hZS`k<F*}p|D5O-K^o*++xlwOJ|}!hGX*+*y~U*=E=ty^"
        "8lud8Kha02&%{+x;mE>Um8jNJW}g&39U#b!J3815XFXyL^j(a+2IanM`bq7*atBy0&k9CU1t-D`dsE1BZ>B;6Xi}N)fk4+7{"
        "HUwc|6-xfFtx9ltl;Jd`^*1Ns2Fvgvu<EYjO#3#EG`znXVY7JEDX!mt;mKRie-Sjh3jSD>~gC%5;AWv#KZCeIKp}C&HJ)Oq+"
        "sf`UoN{NyPi|i1TI=V^01rJI``FDI+uWkncfX4LM$)n(?~K7s$Db%v3;*+yCq1cA49ZYd`*ggz6l^=0#CHT*!*&JS=^tl9HZ"
        "6R71tAJYLPBqduCC_(a8kWcnZlA%-E_<S{%Mlt{se6oBL`DG)nXQu33xMv1arL*dF&v4a-mi6dosKFWT*aDo;|m}r@qY;k_f"
        "rJ%Ikh@r<q@oFWr?GckZR+6K-Cs8~$)T$uHm4K>EBa*e~+C)PAzj3|xB@k4ZEL^d}{b@X+4JD>Jn@CeKwJYl7Ng;Df^4%Bu*"
        "nNI2-OpNRKWS#*rAo%%Y+&;{3+X*yCE6pUM4|JPgSH7bm0OE34rQYqC}FlIgwV!V$_Ley4U~z%KdLT~@alM>ITu--gkpXg`j"
        "HCC2Mol{O(oDSY2HN<UacUaKA!9~g{Vi$MFM9WQDPl0W65DJUFU1*f3bm`*O#;7%2J;Acpba0Ef*T1Ehh~u{caHhXKnPHv9R"
        "b#ooMCO^cJD*&qFg%AavvmgGNzhWZhVTVKg7Za6X#uRP1AEEIz1Y)e$2}i{}tJKatrrvE)h82*VnldFSwyn6GC(9A?kEm2AI"
        "M#k%8W)*ka>?3X@gnFvnRLrS!(iixj?Ce4!0XMg`!|LN!Y>Fdui?22H-9nRw1$5@;-3w^?OP^I3_=8^W_dhTbx`dkFtQB?`V"
        "dE!X0MH6R@Axdid^T&t<GTl%)ttaNwdDO#!=f|eRnBHley?lWnM-btSb3{dCX<HEiu25!rLTT7*W#_d;Y`xMf60Y{MjkKK@W"
        "7+;)*axd9?NqY+gQe`fR>$M-H?aF!4O`z?M(1-4bRPGy?aC5%T&m^3wWaL2zJlI2>&a?~#WYe%_qlp{&o+_0G>MtM7;+m7cg"
        "*#{&p+mWKEIEn^_d)MNMv_KBz?9N%pu>#5c9~F8iymbxg4!aV~;DAO}-o~aSvchn)3&rd;N`r>|B_~w#rymX5P<|v<Gnp|94"
        "6wXZ*qEm{z$7tcc@LM>Mmm;)M3Rv^Xs#2DAN%Lb4{v9Yv5cQhcw^vcwQzk7K4co*-8|0giYI7wG<E=T(j;Wn`uv@;&IwBggA"
        "gH(r<d0y%e)nQF*!yNt}2;L~4!j(yxKc4w92g+h~0-B*NmeDaIkG@z!mGiUPO`&H-$O(F=9cALcUo8M<x!g;JBL}*1xEhfR0"
        "=}dD+^RPLP2v3}FvX(ApNn=VRSnfFCSp9`5St2ui$&;oQ_AucNEjd<8kCEC^q@UsLL;^iYO!LGtqb81r9brQID%6{Fvr0=c$"
        "%t;qCdi$P!kNWOKYCl995S~ozvQoZ{OyJ8yVgX{MI*fz?R1^jvh9k8O_w|jUi8s(!Y$f*+fSQmo$ylsgbm$bsi=es^u~$9ve"
        "|)dT!&?gg+O1}q*;wSL1?>WuF6L<tVJ`bBBU~c*;WNn{y3t1lM5W#D~rWkH;iksj$1`VR?8_DEl0I<PgpqcQ8T-*``Pxcl|4"
        "7S3_Ne8<CKN&2`~Mpophb7X8wK~`jI?Qg(>MID*MY(4oD`62DF13QJrL1Z$dvlxo~3{E~WK^o3>*P5*s53s!nI7GfB9^>jrc"
        "jd3$P90G+zBg?;ZWX6swctUW5}s5S_5GRu$_ZLbPdkCOBy8HBkMDD<g+^fUeN^;3+wliA=-Vo825i}J#-Degv>a6j9I+kfZz"
        "v-5()4u6z4jc8v6k^T(A{ORI*Q8KU84wcY)riy_JUJkuJJ|)KVPUG<Rjx*a9PFTGHWuFGiXa#ee!NhnYsok8z6CYNy=UM~p6"
        "F%C`%%|nK9#%cQ1>2yH{B>z;yE>np?^Uw*x{saL9Bh5BlD6YIdd}+Dbghvsmn+#PEx6pMXXE9?6t|X8)LO*ab5*pRt0%rGoX"
        "5Q36g8XfsO#ew@4U>@jcQIVF5{40!I&)`d-PqDhur_A#^F#?ImZ_kvCR_223I;&8IMsGa?c-p?q41s<6vbp->pq#LB_+ZEQ!"
        "D!^DxDVfIs*gU89{KZ31DQRKop9L{=t>N+8i<?2RYTAHz&vB%uu{lW~_Vg>Y9I;SD)r;ahrKd`0G;?7YhHq>RkeL%s)nIplb"
        "KYRBs`Um)i$GE)&bZkLhyBi#7e_wf$ZVi~uh8`WbRHJ};N3wLYjW^WkKV;wh($|~)E5oMQATzEmAgx?%-A|MH~ClO#*2z{$L"
        "6-fj;QV6L|CA>D7D0>27l?ep+6hwKFiLOW{#G1k!Pa1Q)DMYvuNwUVHuq%l7#uMj@BhoYJ68-P3(^4WP9TC2Cf_y3Bh?H&uu"
        "4E#dDMUGwiEzaeBI#ARW0>PlA;O%_>p!?8PY#(|n$0H{v-#y3hF<Wp_Lzyj^LEBxtz`5?Fa77-bewe1eXbVIRwe$OHqp+Uzp"
        "9wX+5}O(le4aXsD>007v>RNmq|&hhQf6@<gCskZDl_B9VO^TP3VU;6s*f5V|fl~OY%rxl}Ax`3B}z~)lNC3?PVB8%%Tct&B;"
        "okv)Omf$MB0jhF)+n`ih;A7wz<)v(tOVPS=DB-?n1>yYzT=*eU5%VcujXq%Mr;d2z(g%OYh#9w`g5NnV&O{=US81tc}+lDHr"
        "h|1LZ3ttJxZr4mt{B&sA6n+i}gWK*@JiGhhRM$WBg@boC76B{}8`ot|am;dtrdymim?GiuyU*F@}&tBvD&)?&vk6z%lAH2q^"
        "-+z_YK7E~+K7Ea+Up>aL7tj9DzyIp_XV~mcW4kk%B?W;jC<wqAaX0#yd)P71_B+o%`^E(4u3hBJ_2)Tz{S|Rs{P=YazIPbgk"
        "P~HZ0c$55^j~oC)N8}H-1yyz^dIbF&7L)Q)>Nae(c$RuQ?OP?<~k)I^$A2b#j)hsYQ|n%K>M>62G5)6ny};BP>z4AmX${vS$"
        "%Xd9p~mU`1%5RE_!G?ZV?g)QW8J-l85#ab~;bm=zqaU_r(epJ*%aDzmkOq^^Co`gznRg<Sz>*b&-M@_L&5_6qL-nwHH<XEBN"
        "ti$NBv9Mo!Nw;9x^0ZK^O<Ym#ZHuV97G#nm@o|AS-l>8nTin{!(^vs%xAx-7bM5e)l_Sl{erh1bc2W6y}^zVOUG&TnsJ-@+1"
        "l%4gE53ZgFkQ7SV6II*>p)89St2jAoP#nT*n_X11yb~4=<NmO;JSlp2orK6mZj%W<A4XI4mhS0XZmt&Vsvvgkv)2z{iRwonS"
        "jwjxc^(Q;8ay%&`bL%7DgT6j;ygqf~b(t@aa~GMZiX6Ag$owb#&98pK>YeS(-MtX!m=|S-lH8U;a=Vli_mrdQQKKK!Q_@jNS"
        "*MnQb*leu=V|hgs-&ddCh2!!5aCWI$Udnf6;hQzctrxU-O<c+N0B#AiF0i=wyt^ty=kIlI?f(Xfj*WzT{wBVP|{7IB$z@8_b"
        "ZrP8GG|Rq=Zb`0h8RJ10C^%JCa4h7b<DKxsrv3RiHPT8P-syJ7NjaCUWUV@5_@z=9cAGe9q9}D*8@a={@VA^Nd4iSxT+5?I#"
        "U%oH5dV#>U#yesn_xX#2Gku2B;1O%~OR<$Zc|BSulZ7~qK&3nQ9dJ$gx=V91PSP^x?|Q{Jx?I-O;mWuj6_s=_gCw4oYSq8={"
        "6FjyukZ<O5{(K6h1ZZ56Ith7C66>Y^*#gCNON$tfQC+)PKsG#*^1%}a7%DM|Nj$1Hp)S?<x6I`WWmNk}HmM9{8Y2uJ}t-~r)"
        "#4*bmOMpL0v?7=G7ZX{XAd((QH#x{ZX(*Gswj52b5pADAd>&P6Ieky{-S%_&>iMS`v!}4d9>=o0$5@g#4R6Ffn4<4t_fW@I`"
        "uy6q3e>{}+Me?>e5#%U&#%Aj$8Rd&>a}5CZztRrPlP84MPn+3o#p6;?M%0Z666bE<9jRFb+wZ5SL#{zjE?qm^{9KKdvF$AFE"
        "p_Bq>a%xJZ!q+Vaee_)}Ao3_LzaT2_s$Stn{99(0bHD=Mfv-=RDNzv5NQ9^~ACJs*j_8*-BK!Y-Ux2GtC%Ape>Q&dgC2?eH>"
        "X_%BkjT_PSHp;mX4pdKadMX?%9$jXydj`{$N$VqpQ>?6Hj45-<dP6LZuw&hFhHp8LdNBL^Fk88e5lEOR=`a)Pi$`~~Wm`{37"
        "q`=!TR(zlJS$s)8qjcLvp!fG>l%&rjeP=Y6$w?2LM=4+)jmNL^EiJ~rtBv<~Q?7YhHq>Rk1k9-gMddTs*9Iwm#e&pOm=1+|r"
        "x68=<5k`+}C#^P(h{{-Iy5gDTiNv<iOlfBsB^~7ixWYxH)PGFGq-07mgphXdrPk#TUy{%zeZ(HYqmD=vbMtxF5=n?Rh1Ol&;"
        "$r<P{+?iG5}|elS?VxUF%Myn`W8#`0;wtr!(oUc-Wx|~ZIaNS3UI~}*<2v>sb<xti1!J1CW!Z)E(IU{WKoSZt15;NM>LAsTo"
        "l$EUi#=Ad2-0yviu`|N&oRmQQ6de)=%pxJKYzY^qhCn|ALFob2eHg?5sXniK@Sl@*XXDtICDuZ&+oLNE9lzxCpCBAjlslOba"
        "CwLS3I4<FH;Fs$Mn9KDDTvw2T?BkLg95rD45=vVjtzeO%U=fv&#{b)OdfP&q9ptHj^bdD249=?Xe0th61kpzWB8mgB!UPCBt"
        "{%n{EquXkYCtf924fav-p0xRN)u8bqp6)BEjcPK&bNKyS5=t&^FJ_Yr#9^IIMxW)`Z{FAQm(r)!MTR3UU3eokO(e{~8b!)MY"
        "+8I50`|B(oKleDx>ho!<$)m9_m_-@0@x|PaKH@v<=wJ7hKL6a2rJ{Ov{gHMy9bL!q7Z2X{<2M!X^*b<)8A)88BU&+I7N$_#Q"
        "G}_(M2aI1%`z(+UTtH?yOj*RR>ist9-5DMPz{!2+iGO#bCoQ6*20F@>e+d%o)yQ<;`^cH_&nAep3l;!YG^y&%$jGL>3^Y>wl"
        "hm<*yF}CuE)0_m-TN}Gw|X<VQMBVHpDgM65p6hezS@<fBGJ;zW?SOcbz=9u#_`R+3a(rvCW->CgQ)LQ{2Pn*I)h8V{x=Tn`d"
        "g%u!VgCbM*bpSH)q?3}tQhW3=bp&C0xoSe6^W%A#QG;om|X{pB=4|DEEDU{qPNQKinHAmtCY0pBXf@uZB*t%-aO`g+Lmx*V^"
        "|{C?!zMdnY99JkBJ{1LY9f1F5V1Q`vvg!{6IY0MG9g`}fb+My$?N@|%_{B|Pdnbb9namJ8kk0QeyMzSHCSY0^T_IOe((M&H4"
        "U`A;Kp_&9b*7x4LuygDwWE#U!=gz<xau?c%zrh-1G`=DQ7Htv{<x#{|WeJDrw7GdG{3(Q6B8jktlWC12*BnE*Cx)4olZF(MC"
        "aR>ZI>)Ra+LB6MMHv%sT$Cr0%q_?EgClG?+{M_L73ezBG4y1z@F_FvPP=J7q{p=>7svVn9OI>Ed-BlqDGBz66XaKry}X!$b>"
        "$Rwlnav~+h(b4(IBdNY#VfpUtYt|JB@6)vXrgwu3^o@0yKjqs0PbuzqpXC?=EJ|iF&LXOehD6XnNL1_e-_3pP!4SPeoZrE^V"
        "hhbeu5KenL;@go(D}Hq1R~n0oUt^hrk!hQTb<1I4I%%oMEE5IZ-P_<51|cSuRZV)|d0&*&R-8GWOk;Wrx@czp%^ueFIvpFpW"
        "9vo3?Mnk2#{nS<&yQ5`hftzf2PDC1QS?1?7KA1jXNnl!Q(72)ppQ@N(<wwcpgkFUo$V8_{SCPrFNawHLE3?@SxK~BO9Ea4Af"
        "3;!0T=)2fE+<M!5?mHP<t5sAjYlaLM$0|?_X|QiFQ{Csed4AXJUqJhj3L18)v9DKR9@k;rYDG1y66R)QZAmPC(n#w`E9T)MV"
        "R~1&Wf|+9ew_C29^%L+@AK@ZAM^O9mpJ+3t89IJjP_#=mL0ND+L4KJSj9AV03qIJR3ldMTT3Z!QxRE{O1L`Vj=Ro|E|MyLa@"
        "pt1W|yN7Q|LD_N8ZQZT>ayfKmX2|c_mz&n~gJMGC^p}xsPQ<fpirqSe_rklKeTWDGXt8NeH&E`_M)FVe_s3$fb*i(JCIn5py"
        "q=uzPW2MBVb|NRB6EWNuC5d(c-yj@RXQUFNrua~GLEH*(xABl9Ks@LzvOL`4c=o+J|HXA|n5G!c_D5T)vhe^0<96S81W8Zq`"
        "{EQToNm4#B7J`Ho?gQ(&kMiX`~1+%}6zBuvsUd)AQk5QO-53Y=dSXLNHb4mDbJ?_{1E1&UGLMsx<sLCX_B!uGlhtbA8$lR<s"
        "G!;jXV-6L1RUw{up^Ga0O)Cxz%9BUtmZojDpP`d=EPvLCao9+CcNvQhTUc}2!J=pEIJcBz9??<SUXFgS0^NXZvh~#)MN)Grn"
        "gKOseZ?a9m)dD{Lu$-pYV^bD?D}L08?IT{_dzxLE;qCCS&vA(@>)|Ecy%6oFW1m^%8P!e4E;zMEf?m~`-+>sR~yjuORd&9B2"
        "j3csG#kXjrKEk)*km^9xB5yU_jTeN7JuGGf<9tP$!JO^4FFMgP5qwaF!pgrR##1p;vtDxa?!c6{j#4+j6;yEtggk?hO^~zL8"
        "aFA_0)h3IiMo1UeH%mF9GNI6=N7A}Uh}_9zH+MiJ&uBXVxCsDRR~((rTsZc5Ja|HbG03!mTo+xt!qk>6J?jLM?tWf1B~CDs&"
        "1t}>LOxJNJse@j%J8Y2EXdwW()$<HkF1)uS^SbHka52~r$ZpAXD#JEX=bxQ^IKHJUnJ8-mC=;AhSwPRXm!a3p<rgo+MrJ_y0"
        "w7r1&2P~{TZpS=YMoDiO{+-KNdFV-o&z<4eU*F*A?_cBmPkzG5k3MDO)CPLbET-kmGBQ_Wi+1^>`ZS^|k|=94Q`)Mbs6$O?V"
        "=7VBv^(xPd->VDytQ>5ryKJ*<VvQcXby|>0@<?6&B0AwJhQ!rgX??w=)KFoGd6D=-olTL^m1lFF2`yU=vU5WWzifK<UYc(f|"
        ";x+3}SJ901NX1s7jqd$((Poy=5_@Eq{DIAK1H{$Jci-xWFOeDNFRDZ0=f3$Lgu`T_DGkGBURg@;&IQBggA^X1p%*1#<2pbE_"
        "f8?J_c7fh2nxah?pqof!mF#52o2ne6<#W3#BNlC(&j86;X$Fss98E{kAp+BDp8_uxppA4|};&<EZ{QS9&E;j$(?iaF{o{K@y"
        "Ts5F>)1(D)$zv5r`H-KNmuYUb=QtavEIg%;Nn1(j#0rUy?GA}2X#^OkFOySItDhed6NXhifp2h0zveAmnt<BP{E>=EeqyC@{"
        "&4>=udMkBL=$QYsmC8LP3?oIT`%5Y5EJWR}qO?avbbSIb4awxJC`LbEK-E_+ObCsmI;!@VsNJh!-cv=4zwKwo)jBr6?q>VzR"
        "jfU1rDl66?kz<Oyimp11q*ABxkVzP8&J{wbd@kEYC32^*<FrqK*NHA4i+4;vhZmu&4;WsJ?+6TqD3=kp|C?o)|xWX))We(uZ"
        "-2{WUor5uqBm(HF4DLHi`sj;XxzY-=4?Lx9iycP7T}Mna8%b7NcrOLbWcP^44U^T2o0~ltxT_8gX;8iEKzBVPS?aNepyI#)V"
        ";&wv|w_DvjKAX+oR1e2I2S&hKCR^C#?oeFa<IXu{R6#53x}IOd{YSTFP><Em50P(_gy{cRj657V4AlT`(?nV&z4g@u8f*wQ;"
        "CKex;`zH#~ISFo>hW9oJaE#rdDEVjP8md#gI(sOAoc|C;~hm`DieKm)!Eal(_^Vt7k4R8MKk(=jS(^-yoM2B(IEfzpjLxmW6"
        "izx0=QZ}q-;d4Da``H!tUOvw(TQqSsnKz&N=1)H4sgKUF?Zz{d_o(soxo-Yn@q82M4TS`IV|mmOO?*Y>9eJJcllM6(we~K^X"
        "SXMb{gr7{N8N>b&NneD9-%zs0p6ZC_B&&9aIub4b2B(SKb<oRb2w0$%npCLI93)1u)J^<OA2PwkoE|Mh<nh*KK7-@*Q+Z)7e"
        "5VK!b7-|XHXV&@02_@ay%&`^XEmr2Yr3yc>T_c*JZvy&Rt|~Rphu`M&?WK+0Q>Cwj_Z(Um3H@qY3w>5#~!K(i=~hKVBH-#5L"
        "v<WQ!-aN{P}@idmb4t2{|0W6EjYpf2@3tl|FyZ^~mVsVMxt7j;GKG)xiqQI#@{#l=B1<^6Vr6+iwVzx<oa<d;XGGbd4$bU)h"
        "Y|BfZ`URqow_>`%ry}3kGCX1HojG9uijfHI9w@aQxGPg9IHXr5=4eG%>N(Yr_hmF|A^%w_r!f?wlY(&{#hH9vUvi<@z!)k2f"
        "4y?m&G~Fi3J0&AR4ccA}rjb(ieAL30%kwz+=@PonSFrAwllJ2lTAtI;e%eIKDI=ZdUG!e?(0#(f@~3^MyVa<BbQp#V*v3lH^"
        "cA8VvWhlg<B$qXUq0pCd6f4Qh!$SMh#K=oiwNWce9;6|CJGZ6NrO|>TfpjbW>!tuaBVK7V!aO2SdK7FlT6fl&sETS&L)msSL"
        "U+oN`pAIUunX<LnHKF%evIUSWG$+7G$HSPa&)-gte#U(ss&@ds8XF_8=67^eH*N|Mr(3^7t!FY<s5>-B>D`(LAh!4m2GG$~*"
        "MLy5cEUMWc;=fU3BMgr?u(;y@M^1+XaVF`n5Vx3f-FKKS)V*oRzbM>G_7tI>9;+4s&;c7M{uy7SejJF_wMrtrjvi+JLLMxMC"
        "d!2YWZy!n@hZ=Q2opH)=;X$PcaN=wmbiFiHhb_coL<t#bU&(j~g!_kkg5$et%)DwU6xi5bD0ndJNjlCb7qqJLtx!ZK}{|YKK"
        "1Uut-$Qj0LPa>h(q&xOH+ce+6kyU2KjA1<GiDhx@x9~;YEvnBdBJbzz?{5E{vH9-YVqR`e=gj<cjyGkp!=<>HAS}(F!K#u#)"
        "|7_ei@gU^)cqLZW`61MZB`{>jJy}E;vvcs=TMX~^;&u5cv42@&yRc$`ufQ6`kfcA%Y1>HyU5(i$Z@-j%$MY6`~yM7F@$<D3G"
        "t>9;YlLQn=sjOSCK@lBkOlA)+;Br(~uWHbN)=0m&{^qSpf61W}phWA7$tRIFe?vKpDyW{9q~~?!gxF9cmLFWM%Oz=9j04*ZV"
        "jAmB0Jzza%H{9twj0AFOE)QV{SB8VhI8lr@d|{9yRmC*rXU-HpODZI1oc(qxp8`F;F7pYS7YP&;CyVnB&`Lm35Kd6f5SFbt~"
        "E_9=yKrn*mqZp4IXqYdqtWTaJyeUlRV`V#a5nP~gcF%0BV-jPMccsBb#Ud*8%F6O&GSjM`;CfX*PtU2yv-9!~Dj(O>RejXiX"
        "8t6ISOxNiq7ChxgKd41FXh1(?MA=ayOuUpsddi1Q6t|a(c4K9i62qVwZGSo1!F<f)#UwOI5(**0yfDC%N_b5=hG8XZ&(^T+T"
        "m!cCDhk{3aO~95a<+>0GgY*ouA$?Mm(DW|c3iHSZ27%h#kTk6;@nYydE9_;#Eh~}Ba)Sb=3-)MGl`!cOUv1XbY7^#v0lw=OA"
        "xbFk$le2#C(^&qyF6I^sDgc&%eiC@irsRH?!l)3Qm6VMK#>2MH-e_lCVTQfGzSN+;I=!jQJ+bIS&iXzvs61O{vc+^93LN@)I"
        "<@S`6cQuKfBVuK)Z!zI$~wdq1vc>(xd^-)Lmu1wXy#4fI{q(SO0nz<CFi1I1MKcvyXC9r|Gnno*UQr^XRAno$kfel^RU>1M?"
        "f!#w@=7y91{XAa@sWb$iEDXJ_Z)>%NPr<nNWGPD~iC}}IDZnT=3;dvA+EvKMWL-~lEu!eLV(T0*$Urd&};EufB_{B#&y;#rb"
        "h557=Jizke09LA_n3pk)`t<3TlV($#7;<xLo}634@v10J&rjs!!VGr#6K*C5%k!tRswjZ@X%CB*UUT#V6ouUPN5}QajeR)Nf"
        "~g4mCgpR!$wH@Q%AX54o|KXK^C91ZzB+QeerLz)GG8F)E;6?=a@;N>^CiixC?>{|Nu(`<7;73a))eBL*#wuz6QlWE9mJQ9?W"
        "bCsj=v;|rkqD<&AXpfIWw?@-;E{gE-I5BW=Tmf%{jAhM}8Z3<XzM!KESeq>CD%p+<d)%`1lg;v{~4qzlkH{zu}AcHg#!_(VQ"
        "8AD?5sR`o#~$V_hq2P*^j`sVSEykjyR5)0bAT^~FjyyzXNAm0C96ScYaO7u`@1iw=8Pd)iCW(@rew%h8XTDecu$K2VBlXCZr"
        "ju!QaJSF!DSHM>7-V#C|>XgTGf^|XVw(`rUvwXx<|6<sI1bYF0z8_GaGW*~iO0dpKtMET<gc7zh@j}oR?){Qz!drK(qRf?)3"
        "WltHpaUJD@T4p)|3Gsy!+n9u*--d16NZYwaTF=!|x!sIuK#iuyf@;u6`CzdyQ!@^k&<|KBYAd6xza0HWBbtFSbbV?Jy;_WY#"
        "hCjgJ<tl;Pa9}IZKiF)fp3ozb+1}zlLmMrneC1yvbKQe+B|}Nk(6{6qa9I+Btk!E#W+wwj8{RTFP(UI7V*wPvb0lc5%R#RtJ"
        "(WnC2xNE^cR|y-gG*2;lgCc6fq4;)cv?)zR8k;nas_d!SU@qQ|dFye8CTY{a0vvRX8@-Z=S>FE_bu_Z7*9cIoNr<ik(;I(Ra"
        "~H&v_@EXDVnr>A<sHg>le8d7mEDxE7_fu+meGw!0K<pMkPoHOmfdpzZMk9DVh*o39;WP>8DNAZH{ot^@)du>@8n6I7c>dPf;"
        "q9l2OW)k1H#tV@Yyw1ToWEwK&h!Wb{KDiuX#&K-Nb9c(V=yFLZ2g?F(i>u#18&R}K1bedA{#h>&5*3>yS$L5LU7M@>T#KrlE"
        "ytp`nU7pDVp-UAc9={;tVV301q%K90ig^fS<fDIdTn~=7llIUz@TUi0OATkf*Lqu=3pt*Yk@@o=--Et7a=b3b>oUKMoV&=}s"
        ">pG>jLg^MumAa{U+Q9=*tndnj#xIja#>y+$&%tQv2$jN_zP^2-^Lbs7q*Cdu!i4_EB1a&iu+JU-iIdmUi_(nIN~3|7X2NXQ)"
        "f{X`xt-s_5}RshCESZrX;`Q$2|T1TK2uyz*8UA3H{Pdm+EnDD8xKe!u&%HRvmY<?641ge;)2_9yEg{RDC7bH)gZrMgu!<c-V"
        "Q>%bxce*!Wf*Ehp`)J7J^kl!ca)2G$-k(RtcU_t`2cHkP3r(2}&IK$sPVdSVIj#xTbpP5hz+^kX{ILn@(}Dpefmhjpk1%Q25"
        "tFxwf%WA-@&`l2un+0gct(tWXs?iU-W+-*cBwfYX4g&CJ*2&Nk<7Zp6^eP+=bT-v8XIarK(xKzBZln7{h3b2k8(00Z}`&l#X"
        "XKdp4(yj!|qeis-X7PSO)e0UmM-Wz>K}dBhCEev1HfT`xm!s*|VHmVdeil~}p{@*q9N8pVvZvJd!m(F2a^{_G&b_#a@11{+@"
        "4s-Ej*1l4YQk_R9uj6drjWbD&i~x3S=8msV#5+Im(L#K>ZR{Zsn2>R^XcE;;OdWG=JG$DXWni-^_z8E``OF<;O}4KiPu-K>7"
        "`mWzvW=dyB2m`Urfz5BlGq;S#j7YD&}gRGEm%`Pkv`Unhjbsqe}eSwKVS4;#jW}vH(@PTB#WyVCdN=dFJg2PW|9KiM5#|EzT"
        "i&K_babnItUCB4Jr3kqvRAwG>h|TEhHita$en(EPNC>a8jocUUN2oq?%OM~GiRl=seTq3741bF`_D*H;vBVPPQ`n{qkZRKzx"
        "C0<9&Fvb<;-%e4v&u@9gQ`wpJChp7zu1}ExLIaiy^ZgY%C5TwToz0RB&EWMc^Jc2Uf4{LQM&VCSM!c2@Y_u|P6;YaVidfT4^"
        "Ii8e}`L9F12Yo%{cwLUyWqubqcagajk>hq5nLhys1{UySLms1+RMF0|v?!SB#D_2i|Ak1vbfMou8~kmoiigCGm@VN^tkDnPk"
        "C&3Q`_V+)gE8(wY7%DRPYUE8KD{JQ7MUr>|KjiX>A$|k-|;3-+*rb{%T?_Ez|X$-eeAv7NbUAqJey0X-fLjxv04@$s-j{{Bl"
        "J6~cRR6+=F#v(F<UP;aPS8U*zvBP9q(4N@r`P_PTOdou(IYkGwY7oSa;k-)8l$pKI_A_L5q6KNN#HxVYTr@RK*ci6-!WcG#R"
        "V1(T!?RN$tcVI#dH%kvJ&(Co6)Y=Oz%+pdfBxI)yDNp%2>g{A!jTt--g$jAdMnc2I>{v|~^HR7tJD{d!Rqq!}@w98`(~M5^v"
        "`Z8TsVF2*ucK<nvw;%GV3NXwaeYWJvcZ7#;ULq}Lu7{QgX;t2FcqiD#as6{6d1jlCSeTy*;=91hTMEasAk{3o1RUbmu{1o2!"
        ">C61pKmKsad`JAtKYz}~u4Skr9!4Me0EX!MF-6~nCE`0+Bff(p>K^euDOJB1V(t>(jmGF{WJgY$GN18I=c(6*>3Ysf=W{ytz"
        "g5Y>EA!cVbw2xUG&6S2$M}Uhdd}+D_>Pl3@3#<D89|skf^{e7(|*QF-2n@xQ5B_~`IPk)qZ-I(=k=xR{-A-z18UTxg*;}DB-"
        "ouzusu^$I7a(ZF^|~A+%6l|p&c-yl-l=)bwW14vdN5geF0l<EMv<x7u&8(w%PA^ua36k7CO(&Bc?i%7<cL&d!6lGX64{gEe9"
        "Jid1+xjCu>sJ?a!b~J)0GUk1#LiF&r`9!4>swToHHEkT{KJ7HT*$H=n1fvnLY-d%XC$B6~W^a=u6qN+Z88fBn@@KKrdP_GE@"
        "rI{h1%qVGW!H=Va$Ie*8Vga3#ePs+%Ab>w@{S3{21<#=7@KS$18WNt;|xLro(znCNA%h>9S=85VI7G*xjlAK3bkU5PdxdAli"
        "1kji@ow+$PsZ5!MG5j8kLEoe?b0+h1f>~$C;K!FP@YmO0<;PcE;m0@LkSB`Fl;r!rc$GabHnHceMqxy?^RkCsSKREn;^*-X="
        "JUiSi#Yr@eR#GiQS}yM7}8)I(qQQS|Ji#F=(z4O{h$BtvOua+-6X5`QSZG=(~G8P`i#0{*>aPcELpubOYTK(aY>xSaZ_^*A&"
        "`(}Cr)BQ5(sSxEM<XZ3oLy8XRg^~_eV+K#IUjM=bU>qmhG9*)%||&^UQhP_sygILN$9|U&D^8wL)pMr|0G7Gio+HrJ#LMPs>"
        "@I@V(Y43*8s0XgXDnqAd;0U?D}l`N&5-rMhaNTw31a5&R02eM%u!<ms0x8<77l#p5Z7mLVT5LNOvkIijXyhYk6lo<(L)IdBX"
        "SRdEEmg2>#Mj=ZlJ#gJ4m1F|8RaCjbjN`pOpS3Rady+x0%PlIWsn6{ZRI?h+na;^;Hh@6sPJ-SiPz^+0@zr38SFIRKm?e!SP"
        "WEe*sBsZoLToFouGY&s%EK!v)RPWbw=&cRxezlUrH|jZfV+A{3sTE3u+b8Q;Z15(=k->XEegCh%SN!;2U*pniqg;A>I|nXzF"
        "mY)!PrWq2%(Wd{czYj@KR3+jnGvc=GpNz#P^r$RUR#VSRf0YIUaX<_VhVd0Thx4E53ERh0Dbsf=)>=!K4S^>S$<R`EWjw4hb"
        "-bgnj9)tROs0>zK*7Y8)-Vw!lwP3X`X1Kbzcje2i9}&!U#t$jPkQzenZ?l|3<w2{TF%h{qsEiz3m*jTET&96%2pb%;1-ebj;"
        "e=e9l14fg)1Zgpjr&k=)iCGMjSQadi)SUYX#)t5fXw$|<&g`AJqC9i?vXI-$qu$d?_s_bSi~72#_Q!N(d-)Us6aIu&HMNl^`"
        "`g*7f8QVNE?cvvI!<JAuqF!-ffy1!UP-vt-_Ph07K+Q#4&&sQ_eQzf*YuP3}BiV#OSnidPzrgA2pJUl0_p{ZUAXO|^0S(nWI"
        "nk;r#B(uX2#|~#ItFo7{I@23h_?_s2?xHm6ejE{>zuBkL8ON^Do5Q#^W-k(wKb47#(M5QYKOY(dS)>p8=!Ixw7Gh5H!4W+lL"
        "(rW}bgrJ0=lf3~>PZoiKOgZP^yeY!_1j;si+qUaT|{m-MBOeTa*H^*rI8(W3A-(ktj~IY^*Qrdm*d6e;!qm%{8(G)$3|HYwW"
        "*8I2i-|s{Ct*YEEaAAYn5|1EhuvP@C&}n*Z<=p`@gz^iEDN2d$orBZ@7gN(EeAKa_sFj9Q)=n4!^q!_iiPML5(2bJv}^2hU3"
        "|EM#X{GmkQ~s?h7_y$X3?{Hycix*gWMDj*g2pY&h*^{pm^?pRB{WtyD<!c*MS9Sc9xzMNy{|S!WT-?p)NpIhc2-1hXaYRSM}"
        "EPXfqe7Ni4m;V9~pV%Tm&+OK1YBNRVZ3`=aW1UM4NXevfAaI>t}^L`7v6hc2u^{4{Xa6Z~C1(bLaLIY~l-3lyYQZ~<&(f7=9"
        "dY@S>^zc;nl^`4Rq=xbsdZvN>Ut7(-w^n1{t)O(=O3K;{0^EUkTLK6vmylE+glk8-FvRP~4JU_RFXQm_rR;jXoW2<Yn@+ljs"
        "13s38NrJ`e(kTmcl_WtFY)Nh%Q^9GBkj|rLYeihm)sn?zKk8$>KMFa=kVzUvO+$K!jmeEx(`#-gOr9oh%xd3v=Q?t37v-{>V"
        "DP~1_~cgd4#Yfavp0l7qB903GTQBs3r4IMBI-y<RJ=UAI8<86ndsA`sFBlHK=+t7zTBi1`BCE>!#z0a(?k2Ul;e%zcD}I8oO"
        "RAXU7{A^q(`+^OT0xSv{+tDyDM6#1eBf4;zC~k12(9b?lvsoVf8ikG}OLhp)fPlkdDn^OMKf^!Ro<PSwyoZJ=UTiLi$KZBZ;"
        "KjUstnF1dY06b#9QLpGv9J}ec=>kCG24%%~UEo9#tOF8sb1O3x3+NUjaPTJ`?XQgM-NZYv*I?q=VRuw`(SsV|UBJeATqiK8B"
        "oV<n}ZLu;_pUhKbvFx-bFyTyOw<VsPCJ7tzylBh~#3s2PL*zZ^!tWMRY93Rt&mO}*OEkMIF|5yCB&=V1+(Ik~ewY)2KRB1lk"
        "oj0b@4ygs2PIMWV3j<GIrKpe4Q-l}=lf3~>PZoizZ~%%^wEfVeQxM=kq;5Qi^%PUsM|$EZV``+wJ=hh$9Q=L>#`qaQ{H^mW-"
        "ek~wlAwQ7qcSkVOHfVpeFeNN`pLu&+efzeKAX=k<=;E#04VqspVgIpMm467(TU(?$c%l&X>|Xqo?bFk<C-Z^qe=+J!7HgyqR"
        "O)T*}0o^;owQq8-*zb=1Px)s5`G(ZI+vCOW5d^vqgmI-{d`#!Ss49^s#eepDtThBQMm{M|mkJN!@%X_1X+kPaw?KAN81njYa"
        "KZOdoFsTww(^$h&7qaKhW>rtQ{)S~E@q8e197|`832GwY{7|81=LN%mEH*UwjECGLaG6C)+!EkxXZ@tVx1iNF%Sf7i$J0E3#"
        "I!%*RY&=`d%Eu}Nvmh9T0VQhB*M5!A161ClMLDEF+LMoNARo<82I`SCRKwY*M>Qx14X8(S7`7_ecD+MLK~3DK<M3PM?7!|}@"
        "Pd)9v!#L=?45DZH|wPLVkJ%IYAI~VLAz1I(%#xzzK4AOXK(T^T<7b*onrsB6-?Y%#ky$=trsfTcXc(#-&xIp=a(_Q-^572j-"
        "u$#QX2Ung&97CB|nHX=ss*=_n-;=9ESM&sYrO3rrZElWq4zaxEE*i1FXzkA`E$~N?L?D?r!Xfo?g)lC<>j&^7=d+8?$h1$fs"
        "tt9Q%4DiXJsZUAb(Ys%OKQYOep=Wq!b`eD~*XiF@i_nV<jqecu1ixA+#Xu=kC2I=@s!*To9DX3JQ2%EIQ$D}_W{xI37HRY~O"
        "a$;j!FG5+!)4!$<Yp=+0!_{vM{dG;CB9X~?rQ-^5rv{jgu3B7(bgDS!+69_4fBW_g+@?nqB&%?4uj%in}@K`;hK)*$WaiD-@"
        "dsXaxc`5tfSkCH4wXA>AMaTIvq4)3lCylIss*<WhRrr_3u-F<&Ono|GWeK$H>ztF<&aurlrt4EVSsu%d|6vezlt$5*F<)4xr"
        "J;AB3H`$VG6;L^vFx$Leqa#R6$DU`v=DXRJt%_ir#R9JY2+fZ7X2MA&$^CzSTM<@5%VaGewba|>*nP7{!@s0Qbgp>N4y7pG@"
        "@Rg8+u*jLqzW)a=Rkxb`g<V4Bvf$ofR4EugsuVBVkR(5*j@{QuDl7ox6|?MFFhN4WKGp0>AnvVPX9Ad+&$~MC4P;cX*BVlNL"
        "IJvSK|w7hLpSET?_eOzV`E?im~1(@vqE=&^6C;>f$}aE=$F=*_0~xSFx6%Q*P8I!3=#O7E1Fp7T{~o^r7Iv>Dfgmg4RLw8I8"
        "uy#_SHR(#9Cm~ZxFNqGp$Ek+9aJt-m;B?AhKgDMp5`N-NbS@)!!)+safkD7%N;^NL?G@d@F-6?1WbI}Y)(G1AZ4HOC`*7Dw5"
        "!9*xWboiBf26@He|GUF8;LEEt3?EAvNvqO@fn6m-IjnoiP4~rmmK`>r8qP)KDf#W!pb-uw`q5&cq*pam_@O}&(nM+@-DTXR7"
        "fgb3umJl+HruY(v+qV3`)^co=td2P-dslKw4RP>8(p(5y3SY9cE-ZcOa<+e736lO2z^NP-6gkt4>|MVIQyTkWa4@S{TKDZ?^"
        "HRIL-9Z%o6gqKHsz$buZY~h&!7wXJ4_*8KoNWwIhrWq9f=g@1PFq_6!j1#(GO6OvVhe&-mK4F!p2-*Hs%FVp6~#r0e1^Rd3B"
        "K=HK_}*gx>7?r;NA@b;O;hBkn~N{ve4-^9i;`u)yh$c0_}^znI?H)%2cp@c4yo;-30f=HSJCM$XsMdTtppbqNGI1L(X^N#CU"
        "^q8!02vG|d)IvMMj8F{x#NaE>7)Tnw@D0>XJcQmr;_z4>J?B=nz-s0rD*V*@KJNsU*qw1g<&7em3K*dvfpVF9xZdikLyN-?v"
        "4YZ!GMm=1FvcHIiM-B8|a?o+kNb4CBO{blx`twosrm^NJBb%noRPEOgU=1LoECv6vBo^Dk&~34y8Y*Si<c>Lc?Ht|gV6r|<F"
        "bJOH&pu}&yR3<9HOB~PG>?|ChTVxS^z;9ZL5RQk)zhmpXCW=JK<ZK!V2!ws(y;r`1>GT(tE<AkfG+X@N+K6wid}*(@*zqRyy"
        "#h1Hz&{c$3fJSA|f9j@gDTih<bf)=yj0~5xtAZ?TV<|MMQ2feD4)@+LGAsNTgR0!kWy*tjqPGF=sJrvlp|m(3jOYi>b&B78i"
        "xcr<ymveVKEwjB)neLAoy*Xq#2D@`)16V{-IE*=(LR(Kc<NeacGLv`r{G?!RPa;AuA-pR%#>w3+5f6Frx0!uQ+GXy~4?v-X4"
        ")Nu@WzWqwF%BJs0@66lP=-w{o4Wh}XEGGu)ka@vats*WP4GJ;hns@QzCijJvDTF#Wyc+yJiw3F6JJq?fBgc4%ih=O%zY8iT="
        "hHbAdWydRP+4=HXc3y2@_=S2pE?1)(%tJM-MKNT!nammR946EQr4)2{N_$mEyJaZ*q=Heij4RL&Wm0`m$+l|^?6|t}=JUR?N"
        "_gG_Z>?eY#ac?Y=b;!VKstQ0$ESQqBOJPMEp3-pvi;g>w!B!zp|_W^@4Ahx&spfZV50wmnV$0|TF#kR`KSuxNG2r%`IHV6Q#"
        "zs`zbgmTh?0_#5>)Ht$f}e~fA!KW*;~%MF~;s!tJ(TWC7ov-v^`miw7*ywGPmidgZ?9WR<F$=CH!*~Mczws%zdOKKTN72o?v"
        "AN`T8gl;~qd3`H&zST(NhvB5xt<au%^U-;WJ>z8J&)5nJR#l%@JoR~$igo&-a*5Aullqy~SUyr{b=h`fi)==+IDe264%7$L@"
        "Bj3X9GhBU03DWmt2izi<k70$uG{QLLBefF=!?&o@GnXRDusEc5C8r}v8owLj7xmb(D7Kyhd7)gBsx-Axp`V@kBH+Vkm=*~hp"
        "QiNrfi^daMS$VXd6YpJS@&^~#du^RCn9nsKMKi2MQkzJiTSCgZWVAyC*tbjRoUNc^#!X>chG5QDKVfFmIhD}&ck?-?kd#vn$"
        "j}TGv;0X58>XGqKWf9v=u5CGi6ypZf~sQ4?^RROt!DeV@i}?TJkt81LD+4J6Oun3gD`H6qhAw7k2;cNsf(ycTZAtB&JPX3|2"
        "RAbp)qTLpn2Bh_^~3(m(sA$QxfzKl!SeOJpVhH=vc+^u`c!xws3Hyjq|6D&&l)saS-*Sh{(rBya)YpM7=(@^t#B0h~7oyc16"
        "_fA|kgKj}hBpO=O=viEeqQFt}n(t}m;yy@X?V=0aSt_hLv`EG`O>Pc<*R^8}AP)5xKhm(hErgw3-W8XhY}-cv+TXA;em2HIz"
        "Av`t#*oU+h0W1#h{hRx?pv`@R}zUUPC9JWoFXg_CU^BFB&=k2tdt3Xm2L|lCelFE2O-LV9_;s_~=#m5$cYCwl!n^`E!^>Ty|"
        "xiprZ3v1}|^z}S#r2ld`9p_!N&Dv<2GO+SV$4#R!T+HSR^&EJ2C3{}4VDD?on0R#=6W1%*|MnWTUR{BrHxtc}PUzq1F(ZmT)"
        "y<<<hiuq@cHDq+SS2KRl)Z(N49ie-r&76J&feFSGVxmN&F6frT6o^=SDg%fwH*DH9Mqm6UY^qJVYx75O+Kijpd+8nvsFTW$8"
        "9e;gg%`I-*htm6)SCLbab5alt`OsnJT6Js2X`!8ir97CBrHVo^s$VCCGZ@l#CkiHwP1?kLBujU%e%J%aP}L>7BK*;cO{}fo$"
        "}HN(u*LDBJQ#OurLp#23iUT|}}innZUZ;kqCatciT<KflG#fBQpPcC9Dg5lN|0!k9gc5q%hq`3qQ{d>`iE&!P+d2a3EugEI7"
        "fPHbuaUq8do|NT2;7~+Vug%fQHC&Cd<mOhkh$vq?{-ix7Cj;yx``PMw4M{C7)CG98d44r5Y_t{&>&wl%3mJcnZwA(~vc@%#3"
        "V3O8m38}-9;Zl4p{wy*srnpOrV$?)&pPJ%<VwBqy$ULdIo;(_#C}Z_$6BWnp=!WblIt$o-bpu<zQc26{d^VnvW879K^xgHWL"
        "-nAB+T&*0FICVoX`pkugpMf#K@Kl`%t1JJsp-0GWy5Jb+Wrh7-KQBXK{H}OzfDU~PYSaBOk}+U6m=+t4<NkF5<;pH@HL0gzI"
        "XGSyk?GdxS6a=<g`12J=Q4plu860v)h#_B!RZul34E%{RRGL!|uQkeAgc|2pjXg*-+pkl=gZIf;xO2mc+%#eD5G9_@Oy@ZvR"
        "q5Jt-pcrxEW#9}iKl&n>+!@*$#k5xHFvb-RejE#`k3u^vU3V8mAE`m!R+o0Zv1s7-ztQ`qNGM~MqX<kQWw|8#<*udHVGOI37"
        "VE@k7Sp5>1_k@x2#8%Sc~IWz6E<+PqN(>ZOV^_-Hnb6UF3yM+?f&68F-rYdMT?V{tXC%I#$<Gh8Yv*k#tVhDAn5p0Vk%n?bD"
        "Ereiq5CLv)w1dUM;VIJ%a0L)q70Te{Rf4E)JFBGod<h*FO|(pE={#?s;fYeAyjC}qLHngDcHgLF|63ItzEQ!^H_L>9SDtd(J"
        "+CiE-kE@+w;1JMiO^?LJzRX#lnu#{ZBbJ^B%`n|7wxE2_`bR~593HKj-5Fid9#LNZ+M>5bGSKj!_B_e-0XUFCB`us#_>|*BZ"
        "VkNvQUg<3%xxJ!!r7wcCh=Jjl*x&a^PAOhptz$?O7-7r?i3?^`w6`&s4DdxD{!al!D$Iibe`hZBbwvHlXh>rLa{=U`+y{j(D"
        "DV?<==tZ`pNm9o=Uwv|m|@Vzdb9h=$@(4d!k&+35?=M0t~t<%PdB0xw$>3zR`5xpF^vFC7O4@pDCyTCk8|TM8Y;J~S412}64"
        "<lDpAL?m!#zIiXZ_VyNTyeui*$0zUd^LYztX+9Js@Mxl+FPk!11Xj*eojw^+9mSMz>dv^(4mz*>|YU5}8K-_C@A&xFHwk>8P"
        "RdGV;dvKKm-MCsv+y%QMg>+-;rUaxz*%*h_7<x72wdIo8l|^nx4(pCr({|Lw(nst<xqazS8i(Ir$-y_u7&xz@d&-J)w~>-9D"
        "q*0W$E3RtXla>tv;L%>rYDSaPt~wk=R<%wirPoY==x$M>rdO!4;2b)M%JgJus262gZCu-JOlhxBXZ%xo?ur3!H!HGRD~1fNT"
        "Tn^;GDc(j<wmDs*C4hT|B3jWpdmd$AmqBU5-Q{3FOf=8*+U9Y=dBmTZBAZ)H{C(qMj5H`Dny@&_^Tc^|__jMLtCIE+V%pqHY"
        "%vxy5*l*j`5xhg}Kut3p|qvqV@Zjd^~oFAStMZ6U_cFCY!QS6nb6pE_Ru{;Mn-s>0M)in>#QtRoBMKqmRUaY#p!a2=A-JmaS"
        "Ki^~K7r5nkmb=pnOMJJszYI<f3w4Sq*yeydDig1F<qX}|J2zLhxeLPzx?X+E}!M59kaoog;M=R((UoRMo<{2lePL<Mev5MX+"
        "wRB!^(>CK^(~~B;rW``~aL=rR<}(Ib&g$6yayh$Sb8+mOjU4{^awgtbP0fKKa+;GckL59N(Za~3Qu=0$^jy%<f6+nHX%kITZ"
        "sdK%LXXY*$4r8GYoD$YOrml?!K$aqdE}cd9D92WM{ca<k?Si2fxr7z6Z>B;r)x@2&txgxXY>qTve18}3`JkM@PF5yuAybNjP"
        "9o^nRtCYJ6@<|&ows(->hcu)#db_chY^)MaPtmu2~JO)1LECfNoSR^!8Mbl%U%#rRC`gy1!h5b|_C6!lW562+1hzppneAMTD"
        "E;v8;4{B74ji-#EgP*G6bRsbl1e<*b@?BOOyB9W5oKA&KbfXyVk~WaxtN)%oM)j3KE!o3Fn272f#%jSt?#cmDk+Jp04zyn5{"
        "dmgt3O{62#zZXV9Khp12UqCRsmwHfm%&-CT^w(j41@6TQTD%ZdLHrK!N7T5my>s)#5BAG>Dq*}s}4JybT$j7i%g>)bv;~qJh"
        "Z3RfXliBw4TK1jVB<{Djh_`?Ab>92Uw<zCHjdqKk{B9}QQ4{48Hu|1vVDOnLcD%HXJ=a%r{FPB&`{6aN{ql8WU2<Va-pfDx5"
        "<mUVZ*cORZS1<Xg5jsj=(|#Svlr?aJ^kmMl<n0BeQzV{;t8*gBdjWnurhy=Y7<$1q=j{d+u8c;5q7^Y%_Cns&&lte<-~hO*!"
        "uEDhF@IDw%6A%bhV1I!zC#CJcIF!1XslnQ4>#yJCR^l1|d~Bc$p%JG$oO4FGf*aI;XCgN821s*T(R4eH<6o<nnk~923?U_Bs"
        ";SV~b&zHJ%MQ-hZ}1&;{H@X|n&EI+vdmqMj5H`Dny@&>u$B>vK=9i+qUaT|{noMBOeTa*O%xH=g74szPQ~=W?Vfm7R`cwpf#"
        "B%v!|SY;Tr%j9BpJDGa(xTreV^I^O$_Z&TS<iDp3iyAoG9^1eb0;~I2ZWVk0ZbX}~XdCG-sxBzKi1{=@0g#l*W7i<iEv4XxU"
        "%LsPPC!ivPfbvKJToDA>{i&KT(L7nn`g4^O_2y$3*HLp&!@#97dS>mkOj>EbSWerdjrKF8w4X5vrl9>?DVt9l=$f|DcGe^e|"
        "7ty>XV=v_cE4K5p6lftc%zzwZ?2>EfCBqYJ=Sef!Bq6ky6K*+p>^6$>!imh7-*h$2>mr>15)aal+bj>Ld$6<#$hF;<7(ENwz"
        "2O<J^QXZ+4qWz1Fuwb`1(@zzv1T4n@fekO#SD}=$&!U=@I-FZ7BQGh4SLHPnFYoxtz}PcJ{ool>M(&v-g^v{nyJl^5z-_FT3"
        "ct;1GJVdd^qtRE1DJ>>2XrNhEpRlX*-@`%I0{H`cXHiEc=VW=KnZcQKl+CPM4t33Mi+S!MY|_LxVW-@w7^4Qze7>}Dcq+Kq8"
        "Yie<!#uPY9JR}xW<bRw*2csb(nbEOfl&-jzCt&LoSHu!F|o<Tj453(|Ii6B1K<Sn8;-<QX?{eJ4@|K-*1+#ueWBlL4s3~R~j"
        "EkHe#k8Z3`7;dH?wIJ&*r2B${)?-F-zrDpY?rlcaszTYXMmt=BemIATH<q&Rs+mWwSF`V0ITzpF^}+8!w@HPw&-}rkue`sH("
        "P!1{y;>m{<kl&hP_Ey1*^YZ}G1BgA0$tI>EX_qylZ>AwoG@D!tM+ZBasNK1zWWx(zxF!2UwD=$-+h%c-<e|X^_5I~-OT=XTp"
        "W65C63+MDEkX2Xj2keok(DLtS|`C+Z@g!YbXKb5%`-!2sFhL=g6B=*UXV-Gc(IlxKNwG<nl~TR3r<@pFOr{cDiENW{PA`5%S"
        "Rnp<oH?3w&6c?@vRf55|c5QAc~vsdM>BA?isHk&lmf5BlGTdVTKcb&(Gdy^F~0j;Py3L~b!2Blc8%8dJ+tI93_QUS}M8+-bs"
        "e>UCL*X-Hj2Y4GPM7LAz5r;vC5?OPNqlM`AOOUUwQ!t3LOVPYw(^GI5eL19Y{wfprrcNde@or-d#fU*faWqWl(uhGJm1hUp8"
        "lF*PqR*RI>^#uf!#SrL}kh>|DgcT8_ZiqwaDOVm*3q3TQ+w*X2%cXRz0NZvc8&8_(nzYb$RxcO=kKp(81nrnKF?hu@$f}(2="
        "WHB!ql$gk?TkNfX6#u9JDy)d#ZD!LF*W)vd30WM3dthpE+wWNdDJ|jqUW-M_VYHRJ()=RWi%YWS$;e)U5;k3P#Auu8_lC^e="
        "aMI<<dE=XZVYDA>Gw`MN9W3I~BX+RPUBkxhtQ}^F}%^St#yFM%q&-4DYI#kWsNWkKr$s(R;Ckp=b1rK5J#@N(EJW3vum|vHH"
        ";x!BlRZEEh_M<pXMA_*m5PB%&%~DA<sObW;kdu3U7(8j3oLNnW2$+^RI8WHhikg~A5yC$h&Jd~p?fuT^vW#deN7y@iR{E%Y4"
        "P!0^dV5|(8WRiBHirw-@FYAQX)rg~~Nt@ypye&eO*c;Wn$oSx_=FW?`jOZ3JqnNL-skB~fFlev(Fl!t{OKacI~{8;bZ+*FQx"
        "xEfPW35GEv>-Mdo?NAr}$NJd3x0TL=?Mz(g<;++2iu>&?X3O!dG)*+K_V_ZK6M57g%VqQ{_3U|h6%(&i2-ncTXPfxezdpw^H"
        "%`)Zu!;5CTR8plG++MS)9iV+i?J{28Gp{j$`g9(kD6&XVqw)|C78Dv&<tvXmIV=2nZz`t6T3W_#N|cwOdVrzdWP}K&oOcJOY"
        "FOTmYpvg;`rBhvGsX3J720~-7!0j$L&<@lVRUeh;k^0sD@Z1^+`l6O(3Q|maL{UVwQ&xRU0An2M#tS&Z%qWShIoIWhq>$Nnm"
        "POIwvYp+3QGQr#*)4jwtrp<2h(g77T(e^bZ?^b-4>^D)eDpz7LIg{w&K_!t(S**fS&M)Vchm5cQ;p$j3*#2mNnEy*~H!y2yu"
        "!-bLhgN7U^iBDWZi5j(Roi}S0}IOqtYU+F7Mre2%*yM$HhB8<UzQ5bZOxL`y+b$sm?-zL_aiJv(NAFBi(dki6EDTKI_33Dfr"
        "yfRY|uAZKjSzYO<$K)tILyG$3D7qDRoBZ&%OVAEF$nVsV-=W9H8B0ukHX-G4cv}L5WKdqG44EfoG@?W9Ni+1zgx;o}a@&n(o"
        "pfDru<49SNY{9hRsC07Y<x<^$d_#Fdbx~4H>x=FW;qkDIob1aB?Ge#2F|a<y<J0bPY#Cd`K&#or}J_p`tf{ZL)nyW&!hRAp5"
        "{rDP_FEG->Z%}>6)x&V9G_wXde143gkUfVGx&lmx>KfIoWu|K*tp`o2K=wKkYz2Aj2>y6^1mmpSRO_#f5S(LrCeU2h_;Aa!_"
        "=q({-VSu1lW8k6kE#-gK@8!*CI@&LZj#nQ5J^r1MG*n$cWzV+Jx>it)0=;A4*$hOGrS!iBQloR$Jgx7i3PizL($i^Q2im@|R"
        "mI`t>A#~gWKJx8uq{=w(cb?C8;xw!EkZ-3-#9q8SJRPrFo_=iwP?xrH@Ue;y%vNYYB(y)86gx!xW@N=j_@8sxc*Pr#?OIoz3"
        "dJTN{SKkx&)xR;{`OP&Bz1kooCA(%FbkBH(@u_H^(bF|!qW_$gp~vbz_&u36xX=%4sopE2`HWT=aHbx~Lq1rHa-<l=a1qkp5"
        ">%ton`uE;67efCPz`%Ne6Vxu&F4Au?ssT^@)YeSkF)9ITH0qE^v=5JoHWq%sG8L32qfj9tU6|*_i_arp0ZOiA{ETLZq(B=If"
        "o7B>})<;g`rPQm@|fGQ~I2`mX2@o7=$D)*TgaNJA<&>k-`o~9NX>D>~|z`z>@gU2BFAf4t#`O@b&55f<aiOnp@}clS0&!A|i"
        "i2;yvglqF$eSdR^p0MDHSUyCdp$5s_Pr$B3P3$Y6S93OkJftWBH8x|~I<$?~Ex+n2huCFq0i6^)q4r;@M#<U6RAnn|+e2)zg"
        "++zEJ@g9t5;CeRr{(&`Kf`;`<7C{T`Q$?GaYGpa|w#Yo;}Dbe+bgjGe8*^)~}OFrq%1wtumcx@uVm9Yd>Mj}}jLvg<h*^mt7"
        "unhfJ5!M}AWIb}Snp0VG(jXWFPwDIOqiR+?ZesmO8;wsG>Amb`%kveCzu;iUi!NbM*!Y*-beuKQey)b{JvtP_g=og}S$4w6s"
        ";BH|$EC;z6{rUDXn52h7%szTw$Lkc#gP&=pR&+?QiE+QQ%L8S$E7&8YH*AdvHF;S=Cfv+r!6#{bI~-_fV5LVafehG!nX2p3("
        "FtVqZutkF{q)SQ%O;$To~N8>ZwZBPr6xs%E9VWRjhcT2Gce@iar&#9R^lCUdHmrT$F56p&2uf+o2?|B7xwFRG|;+5=$h7T^h"
        "ku6?Cfzt%%1<8-{X&ksN0p?ltaDWRE%V{1A_Qwe9zw>j(e!K8|(=);0@o|Ki<`e68(+tI0`Rh$3krrl<$0j-1DutR>W@FTyC"
        "9hd$yyq)R@FUUD~Q#%`9g{`jB2`LTWmXKOjSRx59Q{|#|p{VVgYzkY`w@issI?VEh>7uR^}-=;WmV<nG%b0eMSYv`O^PW$9i"
        "nkQ>%o+_tvwu+&14IliT%7&b1##J;N)zLO-VdH5lrY%K+DOZmaP`X1yahHtZUOA!F$pn?B5Vbr-*dL7BY@B`nCC+~91|6p!q"
        "4nfGS|>NsePyX&#9KYRbI;ZiU7A2pNf<SIZETpVrSs_~;lqo9&ADiYl*oJYXn5SlhEsKzwipR6izUpEG^eg5k3qOl?=c9m%q"
        "&Y2N_ss8VVfg?z2%7?n1GKm2pbERurk|=Wf@*nrz{c-f;8meIdv{SDMURfBJ$CQ_n<$FsMqJ7UKjZg(YuJ;?ufcwMC2Cpn{P"
        "hH={0$rUz^2lOBn039-yVrm&X5L#B?E|5fl0J@{NCcpC9paIv?#N&>TugWdz3YQZz$4G@~U*M>G_Ts0pc##>?hUL6=k*BBdE"
        "I3MHzZzLUDGN|eJ2VbEDoj~vyI9%-){{npZ(qJ2b;e5e4&goaJiWo(|V7KULN#uW5iuAptoK<gP3@ijh#xO@q)EGEGEFhwol"
        "LeI<g^E!I37#O%xO5ep&TF)41o2;N>pGJ6I=}<n}k$g<!o`h1dki1fRQai&%Lb7M$nKCxdlnJRTPruNii)NaiFwt|Ng7)bOT"
        "F-iVHkLDZsgm|{W}y^U-ItEMr-+3{KNc94;OFqeG%ghkho^6%tY1ZNP4vwks;*!Z1NoS?7u-x64HlpqS5wfPi*`&$*2Yw#mx"
        "dGQ@*%&oNa({T9nv8m)FbOIA<z*=fIXIw>R1-r{dw5x!@|;FLS4yBe&ZrP=108ygO3)hw~}<HoN#Rf(i9&QzVpb}L=bC=q*y"
        "JXvM`v2Om7S!pT`t_H^%Tg&`Rz?6?zZ)(9ctu<V9^>1Wsv;xKI8c=j@Ba9C~Rbk33(`kuNuL?CJ_3dAI+~HAK|}5K$FJkSm%"
        "c)?i{*CZOmmMAeZ-+v64VJXMFPEmP?K>*=TKS*LxM%IKIXqieQ?_6wDCT&^XrISy}o5MI^@f-2%jTAzt#o1VfRCBe>A;;WPd"
        "m8KEmN+Yi&U+5of7|)>fypsNznh&m_f>lz2Dx>jshvV;#B)md`c0h}E*np%i3U9M7OB}&0u}2VUiknl{-mzxW?~*_NZ4eS~C"
        "V%V+?6AjtY=f{q--~7G3#d+-PkF+8N+k1friaX_bNNXj>PZoik4C%){c%LSF6woWKM&Enh<sWQb-Rej$Ka>G{vMOBZ0Gp%?L"
        "7K?H;+9#%FN4$`N@C0_mLO*Z@%-qFtFlKSu8uvk&Kz5*ltN=ea0fzWqDJVz6fpDU1CpEkxxC_PwpbADwRbRUyA#r6m%CN?~_"
        "s3Ta0W}homNzCDuSeARD)vkq)SY#~z~~AId{LBtzC)L~(b4U=9kqr6>l~6!sJ$@6Q(!Iqp3wI?k8TeAY!_TZS;0s`pAQEoVG"
        "^IM);Ah(uD6&mvtcUWO1#24u9&E~9PMO6LU=9p^2yPMPVPEo1X!C6)ViC`OCWjvFv<wFx~_HN$e0z4@pIi_i}0DCyU*`D~d`"
        "lI=-bZJspKeAY<k=~7xw>1a7?q+{B}rc-9x&syoZSWVNJdZGMS+O1@<EetPvIR0f4RDEh8m1P*$qZ>04*^oqVWxOyfP1&au4"
        "1#)8fpLck^_UvfRu$T<YLXjM2y%xLRuPM4#DZ*COW}Y5>3|a5unwQnV8YxfEU|>KpwyQI248|5iKJ8&@Z9%a{6Dd`NL*P2SV"
        "BpNy$55mH#yocBCJsqsY7Te3ZN!qA^PZhu}U7q8gVzeu+O56n1|Z$Gb~Mfh{k+>s`C8dN21~RzsfK87RO&{<><RBIrw@N$8I"
        "!m@YPBVyivj7w>A+`;ZJx~BL0<01XM&5vnG?`K`qk$Le`vg3hT_gr4UuWf@OzGX*y}6bJ9-lj9uu<+kM_m+f*%C>yim_$Khj"
        "%5z5*V8?#Xim7pCp5w|><$ci|^%M<al$B^DsD6|16Zck?LqMMx;)_idN6g%bks-g&Tq!3(|NKkng%6=`1UIT&U@xu4~%rS&p"
        "l1Vk?%&F_{s4#>pnM<`EgOJMO6$$KdB(u|=z<6ndU;sAcd3~foSeLtqx|9cT$KH=C_Ca)#hcHCV$CBiaJSA#Qozu^VdQwE>m"
        "LlGRJ|3c87xlWx$3yfkBA*sS-7X^XG59HObLjaM9J%4<k+;ft<Z1&)UufoE_~=dgSMNQ?ZdWV^of39iquA?6Vx%PMgPy1#7_"
        "q?n#DyaAsb=RB6U4YO@pZ)zvoeFoWy$0=7oZ(35fVQ+O;WNp<&oT&O5Exs64&OEw5FKEH3cNE$sx5dgUqIEl>KT{18UNmvWQ"
        ")oOmbs7x=}6qQ618bV$|Ka==ussU!PCx%2ZSXnHaa^py`zoXipT9FDYwf#5ZK2=~q&|*F@c6J=QG+82gKHj4N4spp>cuMoil"
        "jNJpf|1`H%LWRbKoiHd_IEIlft?0}4f#uSoPX3{ZTMenqMRYyyx+N+}CpjI#^o2M<*9VtQ8lZUJ$3sp}x@}3;>S_?>8okhyJ"
        "d=}XyEVM=7Ws{J+wuscVd8Dk(AaQLf!R66}l%*12OQK}Jf_}t6L7SY^4Y{N=WuVxiK{})%uU$&|x*XCsWK+~9M?R`0uUAU+$"
        "|Pb|#}U6Oi{w=bp;v0CJDyNm93792(zS1hfBN}9-IBfK_?cb?o+xMNbS0xFYS?jX<L|xBGqdNAMfwwyu#m8_IHGIPNHfQgt("
        "A~j;7?}eLexQ@<%lJXR#^y!h<kBFK1^e7AhlTwFhtyqS#mF>p?BOoVjdvF_fB%6#pJ;MC4RyCJn_N^6VI)sZ`MikIUOCddfH"
        "}GG@mY}V@gNIw5NY<k&r|*?QxOURZK=pA%0a77TW{yGJ6rfEQHPrE9t(n8g-YH2xkDH_6O-WTSmt@7k<XOk+@^Hw;+_yL@nV"
        "n(LQ`G*^hZefr3f)bu6N3vW)I4^(?XZ6H%Rpw>650@)Sa}e_V`Czx74@%&~acL-BHi;B5;RQkW606jtqOnUmMrk!A}so*`U<"
        "K}g~8ig-c4cnrdrDg0v_gvOkOR3+YrO>z&msQb`IK8!JXK89FtiWBGFFfLI~iimvji1(mB4^gkrExj)CA)<E?xm^);yNJl2;"
        "9Ea@k@tS`GH?BIhQrsEv-^gf@z>1kx?01;i>r9;r?Y(R{TKO9e)vZ(a=!Zt6YhA9mPaw+h-SY#nO*i|)@CmFz=-KW@1ij9fs"
        "egVzWIY!`S!oQ#Jj)vGVlE2tGxU3ukzl{p5t3TdzPR6`i8jRME)j>J-Q7^sYmoC;BSi}*d0T3ZM;yfTRbEa5>fiG5`ydES>%"
        "i)xF(ZOdm@qLN!)J;#NQoF;;M9113IBBII=F0Kv%RdoJ`(VD5PT&*QOBQ3?|4S!OxjMU|F(|uJJ32B%mUe5O+KQmJsCK8q~u"
        "Eiu$C&5G})~hM=lY!fNA*Ss9ORn+DCe0-dM-<**!0w~m0)5d5v)bX-_U=Q$g_=a&;v9!7L!6rEG`bey$PJE1|>pNDQ(#fGU0"
        "n$9^e4j15O3&q<eA<!uy$QD9~I}v|-5&_OQme|9DpUu}9jlVsCV0Q{W)^NhBV+gBE5PGzFl3BVj2ik#B5*t#5KBj@L5Q@7zC"
        "Z<Rzk@l24>$ez$gp_JjM@CyQ3!Tx-xA{}Ls~ma1m4~!}#JV#G*T>)Tec-_C23pT*XrC#e>uf1Qr<VTSYkuX-W9a?wBRAoGqO"
        "B4lZ5|_&PC$7gsX2ZW#odP^=3Wk!=h7$*LLKxuoRSAvpX1M}TyIJvK95QAASL1VQ4&56O~^f{!|z8L_K>*G{U72dyv3ob%h+"
        "?>N!yH(?%7H<owm?AZJ>41Nc*Il{)?;7cm@Lw88GZH2?@BYrUJaIVR&0(2zDnE><Xv-!V0>dE=Sp;Ajla(sM}9ilN}dpg~xu"
        "SiQJVN%N@ya{JkWU&qf6^FFOL?(r5ylUbN1Z(>m=Wuq;S;&hYYdd`l!GS#tmAH8XqlJVBO37P+JFa!K%UNC>HpB*+>?)1Hnw"
        "b*=4cv~pxk38&U7_-c!S6HBu`5d7}g`P9YE`_KSnE&fP@uqJ0A6$$e&hu?)oG7od?0xWS0De}9MtZ<(>b8baFDI#*~5br^M9"
        "->~KTY6pOLqzW)a=Rhwb`g<};NST!k3HSYvFDa?<Z1<nuDjX(vXj;s6`dEf^j<8XcT&&blWyMn=P&(nBlg2Lcxpv1=htNOSX"
        "C0c?J-PLWYU=RJ0q6ng)ZbC3O{DT>Oc80kAJnD$8OYf;B_|#u2*sBwHl6It>dwm8hG*BC&UFO@;716i3yTSxx|+h2x2(6BAK"
        "WasW;1t`;<t#Wx`;ou)1WHl*cpQ8bxef3X<{|K}dVVa&&z%xh=&McPWT#NXOR}jh`c2DEamD)=X?l6$W&9`lEWvlLM@ALh2="
        "?JV`KTVO6mN)JVwbkqRl9;(mqjn#FAjVK|kitT}tV6yvBvFcO}@V4lR0wB3N0C5FJt7^;qyv+is)^^aB{sZYSi8N#NSwX8c="
        "PuT&x@PD+UW;$k;({!pFbx$@6P2NI()L?fMA+~VA{P>i{5a@^@yegXDvIqhk5kg<h0DC-=>UhGdB9PQ35Ly`{9I`$=vQ8aQ)"
        "ro@P2(OGo+Nq+TBVQ<i_VnrW4Dj*{_9|?Xle{_)Z+k33Rk0NHl%N@~ld)1xtT~gk(p=vC=Wl$Xd%<fzxWM!Obb^<^`vfn3{|"
        "TCpyQn;5pyo&^H3v*A-S1@2^E-L$E617GKg1I|2HCO3jXCfh3Zw32_((6C_IB}rG7RsUB;r&O5(>P@kS)RLPQYCffh}zzbtw"
        "yI%Jvb&hdKNoF-jJoiFiN|$A;j0sZCvsGxkBIM>~0Bte0I!#~68hJNr*QBJO>EBYw;cwm)lU<OK`*;Z&SsN-Fmmse432#U7d"
        "PVTz_(MtWl=@hdWr^(#^Kt0?Y}le996q!mR3I+F-4i$^^mN7J7{+_GrAOaUyh_@EffMm?HMa775d=2$+T>BkomgNZV!i8QGR"
        "GUO5BNEbeYQMBh%(k~@_L#B|n3oB10%pOZxbv)<4`8Z$t=1I0Z-a-2#gPgzq1eaew#^EpRAbm|9@f&hU*pN-~x@;2Hr;)rN4"
        "@-X;<0p4Aa&#-(PaR<N_|Dt<Iy=2i!Pymg?6*dKAoR~P<g%|U6?4!(QWbfJ@V#BmB&L@pF})&_O?mUNMBGPnQScuy2#Y9>pN"
        "A>*PRtSaV(}P+nEB)^{5vv(7vI+B^1l)Fq=?9^MZ5?7d5C)b_SWknA0m1ek=q?nw~L5;1pmgjdHlI%j=WsM#LJ}|e!YVIuP&"
        "u?+DP*$1?^L6x~8@Cp0)Gtzd!#c5>{6^vm%d+E3<gCGEp#MI~~b?mJ$26-~96jfA>qi%ahkOv;Vq_18<kH|7$fIxKYdD*D5)"
        "Bt%hg5c|crnB7alf`OS|AvS;AqNW#l~Q|Jd-Lh&(265x!%$11_c8ik)-f@z0UDEp1BO%zf?o@9(C@#8rb8H4b5#1i0)5{!m&"
        "ScY<}1m*BeK^<(1CdeF3s3VqOXS6U7&9vQ#Y(#@*OeggF%-EQNzcUnXdn7*gcmm5)32-D6RFQ^HMI3&W(fGL|SZtQC*pZBnJ"
        "BdZMAbjirgjPv}p<uaf#loKh-4cS!VuknQN$$vca*+1sQaGGX_D}(et$Os^tf&V}WVIFxrM$t_amWXCs74H^M@#W>MG{<{fM"
        "$yc^_CK$@2YW&nUX#OVXjELOM?h>#S&JLhL=%-uO*6w<^W<=r3%lX95mo-^(2)d@V7=1Y>OqNJdUvPM10iYyvGl2$@+i)SFd"
        "s4<$4ajQO5B%YI)?<1}s~PDcNSiIBr5cphPwxN59QL*^q(U{KaS`_hSmam#S1>@*@{~@V)}o;ll6UlN1YgBnYL*LFP#0$`ER"
        "c18L0jW<$<mL0ptZ+!V*!i2E>x-Gwt^o-izOef|=P=l?xQ$$T=^QAAo($*<Ild*9!PfBEg(Y@4m4|8j%SrXaQ|5p|~#{fL^P"
        "wtNEY(Ri1J;B5&Oe)qCoDaw&z^rITI{RT9>W)_=5Z>HqjvBLfkQIUkNIi5xO7$Lnl-!nwe5{Z{Sp3kRy@pq8{Xg93KxOoG4Y"
        "a9eSlkv5N67G&B+#Q8#P>E%`h1jK;!UqbTp^4oWYw5e#h{PF*pEZQFPgc@CQ_1>M6=;TJ!azV_pBYw=-Ca!4b^~!6v+*^D5M"
        "YYH-w=hwn0Q-XXJ^*`34;*)xxc_5ET$}e9>$P6C=I_CW8{Mv!tW!0@!wMv;dfh~%l}5ylOiIw7V#eRmm%u)+fT2He2C~>MCJ"
        "mbZWj^xBmDF~zR$C7o#e_l_Rx3A%;@EE`Y)Inxol<Rf|JfuMmo-x(tNs<vYiSX+jR7tS<m2!0Unt-`g<4qf4%ntlPj{gvLcN"
        "Wm9gxxMYGe9C>XKEoW+6>(+fuI50_^>|ITB4>8;(I{PGx2J-e5uUf9a$Yz<q!QcL3#I#wJjq3(c!p)2JKU$nD!znRq|YuPy1"
        "$~!+42epX&Z3rpN#MhF7e?^K=o*P}6L}XQtkks)Ei3+hLu*4LCazuw_OiyG*tY8#;Z61>#A*3QkNKOSh69sc2?^O%ptFTut3"
        "_2_7(BP#D5==s%JrX}lIKl2nO2*7c`xK~$R6^g+^mSSIy29~x#R_69$dN>_Jq2HT5<ZS7;k7)axPBH1OYDgRR;9DV9)Z87T-"
        "Y9rs$V4x$?~xV;%AQ{z~L!djuXn3Jtel<5e<rMDssjO$nPsgIaq?MTSsb34&IIk{9F=>x|I}mDJbez6HpdKP(_UJ@8kn23fh"
        "ZM_v-|s5LF&afFlw=XPl563veU~ujlKGBx!vv>QN(#A(LQMJV~NJdo<y$cpgxB6Xr}H&X&%%fBpU^zUF`M+jsfeuP?Cs#ai~"
        "hQN^~G%b9p{Eh`=~V&102w9Sa3M@`ulD-~TD8r$`#au-t)aTnR%|3I4ey`%*Ne(=7sEAx<4C*bdhWRW9*NNYS9x^P^YNTEOF"
        "rfhH4W-nxYo-dA=`!Gi>Kp%b&`k?<0cl151DF|hGP5|bxyRjt9$83ltO)EiOE)`zm$NWs(_x{TKlJC>=)Ed^Ft|z=Eim<W-a"
        "yJ)}-;+;%cd?MH^BCX-njpapl?)n$w4`QOP05Is!uEW89e%>#K;gp#ORP{9A5!MoKjQIq#InSG^J}0Z4sUfTe;*NmVdH9So7"
        "a<DV<pUxL#Qo7FxQ@Sow*^8lHpQPR%a973?;KEnN8EnX*{(QNp%<jjsRRcjC5bz$f_rnQPf*ZQEwroTUF==@=4y1f^ytITDy"
        "#(%0wQN`V*{*AwipZTVG$3O)Ac<Eck;4!5;br%ELb=e9xm}rfU<JS(!<5?w>FSxn7jT-;W{W4ou<qVvd=QCh$&_0e2vayuA&"
        "As3%24{yK>FpuZeZuirj;UF1VV?;<i+5OuqV$RFYTU%$-ZuQYJ@)f##)l+rcppljMp$E23-Ne!)M)%0Apv3bfy$%vGaVLhg;"
        "YRbpU>3yt+@BHe255D=;H@?DDLk3T;@C>ntWv|DGIpaStV)ef>V#NXTe{Z4uk{@v5g?6UjX=d!ao#At(jLev5JFBMiq7(OC8"
        "Ky1yD7%wro-Ae4*%HjdGV)gz6RwQqnQuHNE<TaJ31uw}m^M~WxZZHHoYfhJzcYo<@-*b@jF_8T7@KV5x2wtSkrPrDC7318zw"
        "-!kUt6S5*6VMN7t%s`n-%1>7LnUrL`JKe<fdXFUA4p!B_ymoW+bdCj+{;vMXgfQeJa$08dBC|vd9{Ye^~;_CDCN5L&#K1h%E"
        "{tN$N|w+=o2nBH~p`2(m;FUX?6}bx)$k*A_%kdnUT!;+san7B3i$AZMab!kfLRkh~@t`Mq)!TV-hbWN6yeWHc6%vNlafCHa}"
        "cDQZ@bx1m`08s>~4*cM4~ivn4zg4DIy<ZYIt>MSA97%G%EFLB4=Z;cnul_#~d$RZ(bRR%fjGO{~V_?9K%ZHvRt7AN#BmAI0y"
        "cUR%wSpA8w_e(d9Gx6*i_Pta~>$H-V*-|tENvQj>Xgpa-&&5ib&(~nsp~2iEB_(Sfvhcep4Y~(g=-sR^{C-babGIGC?h4{p<"
        ">2j1B1s!bdeS`1X%Dj@H-M&WZ`NclU`>`6#=w6N`U6%ZJWOrM{nVu|L>qV~`rvzU#@>%B{$Wg#2QX&@lAP`<B-sM=sl5NIpN"
        "M<kUm0tU5%s8s1@-`Z>~Z8Z=b`8=7JBx2O5s&~W}(#Glk!szn$V3Hg+YBKqk6&Edk({xnTVPMVI6u5vM2rLG4p<|7$LP6SRT"
        "z1b1<@|D$H#ggb!2<Ya6h)Za}xO0bP5Yur54?+}|E1B<eEO<qIjh!uDJgeTC>o6zE2kLf_t)Wl{K;0|;_O3JJf+x-dGX>lnP"
        "aoT!QjeC@&bl|>8f1ENgnbK;tsY0)sbx{w2wn+9Re?+k+Hahc?9%EJCpc)Z;f&vZ>3vmap)JSn#F#0M})9>5ZQC${)Sr~>Yw"
        "B;+2X5?}OT_hE?jx-HMGs3%24{(6Y_puY@JuiqYeUF1VV?;<jn5OuqV$RFT)KYNRB{nspqUv)A5qLr>oPQi%v%sSZgl$Dm#)"
        "oeOfL({n$RzKlJH>ehbp<<f?dAEXfN7nG-k6+@Q_rLzZ#m@I%V!9!nFE*s`L`4jHZINtu#S5GNe;YAF@E<l}9`--Gkw;!z%G"
        "j671Vh+;(aEZlIyTHyqTjAUH?BoLre@g*2OB1<Fz+zpRkDQah5{ac{Tw%b_C9aD{~dAhiTq7CcWss^cRF5<IH7#jM<2=i|09"
        "(UYD^%aKJ{iA#~Jtgha=&4k7EdQMiFR<#OMEK?@Yj>D)0U8ZL7!{LRdofb@t3ml9}wwWU}vjX3b=Uuw@S+>;wXY9YOXT1O=5"
        "HR1meTw!PQ(YFn+=t!iDm*#3LF-rL%K{?D9X&?~mrN->1@^E~I7(F~9|=l#w5{hs+Pb&>d1M<A;)5a`rPKa;s4rE=HFPK8uz"
        "U9_%@#NJF|+fxXs*Q2h}Q(dfKR=OWerciQZqsa*T8nv-gY0VC$vP6c?rX;9VBbDF!x}ped)RMC)m&|qP1XRliwnYsbb{+oJO"
        "8gsi1X|T7+hR!Bm@W0wlr=^Y*k~lEQ7vV51yx61eH=La?b?CEp^?mGxLreVZKRa#BzNlZC=Df`T92+Sk-#dglr5&5o`9;+fV"
        "@U4nW(V(MCk~xk3(4(MU*}6hR65s|Mo6_;8#5L-X0D-H<Mk@RWtv54n5~;C|Hw4PG1JC57)Bjyp7(obyTm(!?mOUUGz9<I8>"
        "=>D!Gx9m~Ain)bBQPZ4LI7R^n!xq-?OHJQ?}AQCKu1X-^Fp_-xGdrOPxGtL#oJig7q}6KOI9Q<oe{k;;ecP%qL$$59Y9g*=r"
        "Ph0#7l#ZMv15sjiEQu;Ufg(!2rS-kUycX9UCP~2CArXe1+Gl}xPO3K!hNoD!&*l_pA4RR`^QuXw{0t(kxlDDda!ZqcTY^b1Y"
        "qm}Ya4rKLOf}Bdi>LaBa2JV|Gp><JGwxo|$E@kIs_e`T`UOVMI?UZ+SU|G<Gb=f@1S2W{SrDv)|fqa@ldVNAqw)AhAmuFJ6s"
        "ZhG{Q@pu^qOE1frfH;Mc>xX`vc_l>jS7}OI)^onHDhQR=(X$4MhvOa5m6j-Tdb$cOG>!dnZ-fdCo_NCkIk`@nH4oodcM^bDH"
        "()I|G*&3O%I?kcJiP>XioHz4vT6mWlFDMYY>E<6bNn}Vh{S_2)%x5>UF_2gm)3#jtJc@5d1HG_}-%&{C+pPpKD^-sa%$yuVn"
        "F~E*74zqWiRs!qv%?uF0cxO#ww~aw%M!P43z(a@J*$yDo#AwFM;4&m_D~i>5Z7v)_J7TJV4U$v1g;W*m>tN#y<-os?m<)vBd"
        "CWh&iff12XGDN~LmQ|Wcx0NH%HnU#-Q=(}iP*&{Z3AF08<F@wqtMHH<okxC=;*1O9db12@BNB){Ta#k0Sx3U;jgI+43v~|~u"
        ";1hf)oVs!nMSe8ixk|jVLeQ7R^Y(AAm7gY*n^0L|7?&0NF;fur$>&#(Fn3Qwr%}p)33EiEEmWf`)nF*oVkl9eEmb0~H=wJJr"
        ")YVZlrfXsX=bWJEt!YudEqQb^<qYhC;1_FQ5H6aY0-W(r-V?P9fHQL!LK%wkeX=8zy&rKNb4_>`gUq88e&SLh%1gFwnR^4g@"
        "&YB17>R^3A5rbtt=pIX%Vt%F$6UlQP)JGt%yKZuKU;#fx)K##1T=YCAc<PI^4#`vrLZ6ZXmkCh_NmOk90pmYYl`~Mi5@8CLm"
        "LRqB0J7Wt{Y=DK}uUWZv-jKKJYf?*Cp7o32cgK6`o}EvM&9IqeU+C|Z|8(S|IFHYJnY7lU<9ELn;Em{Wo=<b+D+C&`u|3Dt&"
        "{YgtKU%bXOgC`KK1H>rlnsI!9!vqq9zs$!KRj-`bftm;wJM318@-IvZ(A1V~1DOOJ4*xI@9>sPM(K3iAKBH9v(+U!ko!W2yE"
        "@#M%SlBWy6m>q$#B%0|f+Qnz!O{Q>umDJl-)e=qi`a)@+D(o+!bZt4>CcSjC#9hkoE^Bu8E%md=rJE^P%ZtceS&XhZN$QX5Z"
        "l4fRW5nMPgLjpjAe)A|dwN-X>@X`%+)wY(BV^B-&d5k5V-n@aYm=oxfbKrYVRc67(LE?nIYURu<_f7taClt=in=%ybq4&c3Z"
        "_(s5$Mw4V^<(=aAzL|leIjHytPHd_LvB=D$$l3hV>fy&r`ek#*Vo>zPNyk9hn@uY7q8*%pk1DlhK<UB0ayyqLU25<+hZ+YY@"
        "6K0+}8+MKTC>)fnbnH3(J8YX+e_(tlW;TcIZff-fJj2Yo(-UcWW<y5JhZy9jP4gl-oIuEU4?g6H2q#h&LI+4aK)R-P?q&80d"
        "PT&$)0yo;_=HBy;$(Z*7;HWrh;v4H&bc~q^=q`EI1dtWA1D~rf#&mhtfK}4yVQ{Q-8TJV4S>32BOoWxU|sT{92u-l<$o5Lve"
        "VY_C;Mw6|X`iTJfHLvpl&$ISSEqzy<EPcqr>WkCqJvRr(#&XKnRFc2Cbij<QFP4m0(fWMJh-LQ=h*I}3A$J*RRZp!5KEapHF"
        "ZtbPuEU~kr(^^^X%6()4)@QhjmT<Z@N?-=6)Dil$D$9pn;6+x3}K_tM|z^QX;IjX$Sf)X9SUi%kzb8LDwkbQoyfh;2>Pum=4"
        "6G?m>PyXYO0h8q&Ik?sxcB+A1j#<_n<F#NwHg`>#Ji3QIEk8GK%=%k;Dd%!Vo%=hO}^+v*ctJgd(rfpmN3#YSj`^9ZhP1o|y"
        "2_B!!G7DR_+Zm>4>eOs&V@k*fE?SRyCDrNPHNu*?-LmGbU<^00KCe#Wnftu+%~YoL4IvYQ&iN1j>8j%Tac_>BryUn*zSC3pJ"
        ">D}9%1v29MKxIc}OwI!5pDWk3<iwxaFwEB_AY{5*fQ4nB_LSAOTwX$vS_nyA064!h)B{81ZbdyOdR7$2fsVt054N3InM^F(l"
        "o=VL)x>JMbP79`3J(?1&7kk$BeCGQvZmS`nBm!M#FeaTBxw7%3syv8|nt(AokmRyRrq6E>pMf`-{Dw+GiuD9o6;y3=V(!bPa"
        "*K_!^){)$u6u}Fcx{xF5viUYhi{ckirI{11!S)%Bw|ji^cqE@Ug~{2sX~c-S`^9#J=3=Lvg+JPT6b(`&FNEE7A|CjUd6}+Ib"
        "n`O>GQ)~@-Owjtuqo_qs7pfLirX4*{e#WeNpL*B-o+E-zmq}CPUT`PiRd%L9TfG?2+X5my)%z1k?NiG*%<=Wy!;O4SjP(6Q`"
        "!7aJeUwN7~Xk?9fRf|3H1hph4K-G_u2Kke+X@(n<#5@&AiKi1!{e2+hOXAP7Av5DX2(9`w&6^!lx%*9F%Q-bHXbA#}Sya2@{"
        "4&-m_J$GPWe2OFNTvf^|peHW`~yswCc!==>kub{9$L(2BhE=s|$Ac^F836!-&Q#VsjSwjRxb<w1iM-ZDCOuRXqbB{kVP*U~N"
        "XE`-Hfh%oE9I|UzTM)|1LIrbE-ILP;X^L}yvpbfYh-)P+zxkin_>cFF^S%Ffm~|JcS$^4xYi%O7elr#Qc_ehEkT@@$>{Z2*5"
        "p(y2%v+cHX(QIC6-G>OOORVrhT0k{WdzC{#;b<`xijix|1TD$BMzBOPjbG3)WEyR^#2-p0e6x)^$rrk?<S!_hq5{rl|_TLT1"
        "TWM3Y9Y!mEFLi>J+v)BG_Zqvd|PnTXG0B5fjM`9znceB6|0*G-tFl;7ZvLDaB4$m7au(NTQUZ$PD@_1^!<p-~X%R1l+}(<Y1"
        "c3L1gC!qp?Myam7gnLuplEDvTsGcqCc=BL<FuuaOn_6)GaeP^KM6X@nQKkyA-7QlYHYNhQm=ns_3d2^_j||6sgEmn0GCN~Uw"
        ";;+q=7N59?4-sfx_e6fy0FE+9B+3ECMEN9vIVwPR3V)YZvH0-fcu(g=7H6=t_b%a&Q2ycodye^rS{y5MZ`pQd>le4%O=b}Q="
        "jpNBzjU+o{1cllOWai5Wuhx@N6~>mP1Xky%DT|nZMLmIeDZ!FBu29}ZMZ`Gvuj&4W@Bft#UO=9!Ai`lF!V*nFWfXaNG9m&-F"
        "sIQXJ_ElbUis_ml5r2O)-t6mgzyFf5p$9yBknF$*EGcvT&<#Fvy;kus->GKAubiki_)dmBv~tRq|$oXbc2+QSG1;>d%yJ{r{"
        "4Gxlhaceq1TW$V;T$Z+t1u%TT#>|6YSIzQmd1UzPtS2Jz&p$V<xy(&6LUzWc512U2@F5IpnOXBza*0VUFmlpE-Ku?taSEdSu"
        "pUmK|AlTdbYa?TI`-JBdpjNj%zO;)qi(iTuM2iGv2=Ktm!28WW}G8!I$iXo}=YTM7%)y#Ikgm`a6u0uJ?9+LC=GgHU<ZAXF&"
        "FQ$CDJdWD`82!<A754y1ky*{+`y5JhZy9jP4gl-oIuEX#D_EVmG@je!xEMw_~a{3-|u>4XT*=rNXT$f2+e<nq1vdLRtz|;l>"
        "@@h3P76mmqfs&yrj~GdL_-G1b9+avlQm&Z7H_n|LFk){$%lVdMu5=}{vr5L?L@#NuN{1<suCx$l#`;kuA4^8)#K8dh#b5rDB"
        "hSy~=nJ#xJ7=Nyv3inbhM{hZAfzrz%76%J&|_YaOWwMC$$+^_xr^53NxdYq`%B1OSt^W};FjZ;{FYyQ#_?-@!`dw?2?-g6Nj"
        "-*{8FFT11kqylWnNw=Hlr_!;Blyx6NyrcmBf97avTv6UPQ{ru*79#n=73D!f?7`z3E8}rYkv+S&4zzjlLvkJn=Vr5@b~qTBj"
        "$xLV+rJqLe`~JzXwk4Yj5R(QXQ)(-cfjz@20%#*?h}B2Mc?w95T&j*%WC<>N^4A45*4Cxz~Bwl(g}a3mGVk(BFw`28Et59yd"
        "Z@$_PjeXoN<KWbt3bJN)Uz3I}B#lA<Y=)2@(*`)?tyK=E?FD7e69)2ZCw6)1790>#$MDqF{-<00pH(xtX!RkV6%W^U6#!(nC"
        "5wm6z$&pit%Lzs9h#;*ph%HS9R+vMitQWU9?oJJ+Gu@v`#Rx2Fw>bXnte1~?`Mn<_D~rXWTtm>bc;prx(S`}w;x)86s)qFW9"
        "?rb^yPu#fjV8*KEE(aTvIw;GiBc)Mzg0zmT_$A%7py6fdK{~!N26$nCS`Gs)bBW_uLvJom^65=c%y}~4Hh;&bw6j`e3`FBY8"
        "Y*dBy-M8mOXfwz6%GDxe}$U!9bgwP^V66n;@@?l=>q3Tf$H^M&Vr&if?`>S<6buUtdMWiXs9nGO34dkX4SnPDi*^hu)UR>V2"
        "DUi?wt1szG?HC5Ff5q;Ow#q$Ki>HYN=kgnji1?5|Idp06)cabd<l=Fh^kssGC$#7mEzDN|{U_o7BWVZb10#?qPUKdcRc(31k"
        "e&_e7%{~Cl|7YsFocM;r92;D9ad<I{C{X9$0&0xVJP0T;rz_Lrt<gXpbs><%qp=3i2S^YUotyK`}&=P6UQdXd#F)N6C-3S`B"
        "6QoS367@LBWMldEnIi*6?DeOmo~Vy@CUI|-oX+Ga^kjw8ZVIB)95!gg%2ksG1LOm~&(R+@bNH23)?IF8)ukSyD*cJK>xeDYl"
        "3cDM*`}v(LAqqX3O3}Dw;@k5W%>QZWcQbmyRuBmIuS-pFq}BJa|03ncah|C2kmABZRs)=WQH<7Er>Rgl4!qC#08EfA>b|&0>"
        "4H~&`1)($CDU1l76d!L)BU~l`5E<IEe-3K<1f)n42M^DLI_jz!8LNJ<(cp$XpR<%H^n4W5@^@Nt;<gdwMV(<^bB${OL>!qSW"
        "V3GJQsn5#~Ws*cf61?<79(F6l@O^B~dpYvjp2DN#+rs_~*iHijz2c(TLB!~c7GNXO(`zkZ%S@-C0OyFqFxvHyonEIn7u@<(c"
        "LY&KKWpGflwJ4?>gbLiXa`4#U<@8_2v{+#!CmklRZaL>aXwC#3~w?31at(6$^gGsA0l3HdUr9zLQN<p|oMV>X3V_j+Nu^6OM"
        "R-0-Z-KGFqGXtqqjFiOk-ZcyV&*$q$|NRqm4N1hzO5*u9zX`v7hu^&Y){s8mw*zjo|Izcj_A)8!EqQ(xIV%gKOyR(qP^q_Yc"
        "#TfVcAQcvlltfCW+mZUrIPyShSf(CYS**k{2?BA<@>bm-NDL}C+IzKjO7m>VbQ}oP&b$ev}>e3$wg~yM9)c;`X?LPlPTygqj"
        "-&l|NPU7((h8;KZ_8j5?@CE6`LzaUy>sYNpxpeKJ&Zhc<pcR-ZtyTZ4j=^PUNxXXdauLJZKP(eas+y{8(Eo=dn4lJkp$S9fJ"
        "^e)gbuLmN1d}=t-2TC*X`2M|WDlKuNEpd%UQSkEd*y83dsx1%jc6*n@5^Laz&MHp06IZYP9p7YIIsO%LCL+$ATxUQXr;(?CX"
        "5Umm%Ac~a(5;rdL;?D#io2xy2QpvEAHKb=iZWl@NfEma>gmGa1O*fgW5P)(#fDwuYoKl|)D4%F!A%MW61njdpBLa!RJs~J`@"
        "4{6BCN59K2`JrUO_P)@L#_mU0c{sY{shA=sP#!Uv3iTv1Bgf-xOUAmnn3AnU<la+E(dKeuI+6&iQA;AyJp{^~H6o0dV7TzWj"
        "t#_xjw9LsZmJC-%t?=+J3Wl{cyH#X1W*=wCq=<uA<O>`%>H+f7Wg&k$PD;5R+eblUmMT5N+qoc<LFG8OlPV$^D@KeOqG-3aR"
        "+Jg@e~$mNv%+lnIBGK@Ld%6-N}M98FQ0;=rQ}TFf)*anW5xNzC$VtHU-~FhHMn((65mdeix>IuV4xqL3+p?#CqRBc~l_9$^f"
        "#0yeLxnkgD*xW#aKW@88GK?{{$D3vH}?)WPDj^%O2oqH<#{U1u6t^=J*dADR29_tXEtJo+xy(e^+!d8<;$U7aPBya(H2q;hj"
        "vtsZ~7mLOLIB~~S8=jN~`GXPt}cpQq6lJRRv52Z>y@@m%0KQ3qeIFU7p7#frK;m>}2%be@miTK7WR1I3Rv-K4Bmr~eYhEI)>"
        "@P;UKHL+->B@y86o9l`u#2!tEBZ{E<C^QZ6sH+lK`PdPTzwrX|kKV`9`;W8W@F5l+-%rm&+fdh~5jERHa&HFdtBZ)79w)6cM"
        "U$SwE$%i7<%4S?v%W~`v#V~3q-;Yu){S<;+`W&h<9Y8dzrC&2&e`^as|LaFnVCNyKh_k<xZIM!`Pp%wX%IS6eCam%&}bYO!e"
        "v#CmU_Xv4T9SQmn*%fQcj>sKXq80YoR9vf}xGrgZ}jhy)O8&5Z*;_J0NtsK=2vtJbh3ad=pWZh;>U1sS8ZxEGwpTZ6$^43Mj"
        "d!klfWd1lq#}h6B|b@vhY)Ycx_+EN4!RjOp=y*dx8Ls_w$37)7PRlh!1Ew!7llUK7Wv63sxyfhmBlRR53lMD-w3?lBl3Z~f_"
        "cc7LaZqt7oPx;PMHv4#YrH+c~rR4T_wz1&ibo;c=aQof;t!cC<VY_6neZ544{CW30Ugw^N>uhk19CK%T6-|w@aGLAVZKJ+Ax"
        "<H6a9oM}ntKtl@m)}%_uo@wdqt2c3^F^$6wW;R=+=}ws{-4y9e^`Sl0j|FL=?5;^;vn!FN%s?7)!)VHtGdneeu1q-#b7l0T`"
        "?9e_%`S_9z4kaMmfO=q=+0Nuo)t!WdZ3gg)NT%ATAVLc+R>C5yy4fkZnn>lfAKAzdE<VbdFvSGzrTz7pWey32UoHA>;?{fYd"
        "05PILuSeKQ#FMo_+NqPrq@9)eqOR>|zDY_g9m%GLNja#YA?-5Yw7K^R8|>w=bi6doRoH?`O}JcFuNWvE8DfN;d(!!h?mT5IW"
        "LAv8YB%SucNY0M+&A+p~t=eXDr$SMS`i=YBYo)Q}^!CWxMq#61^xu=SBWggFd^TJ+4@y?_OKdnsPxLS7e7h(k+aR~m_P(^-1"
        "oa(Z{I;n2T7#gUhvXVX(x*!7L4*?92+%N{t$;zL_mdSES!4)l`QmrweNEMn#)5a`k&pAkjLJ*AYct{hww8~1FX`<^8%*tv`y"
        "kM820%R2~lMoKqwzT7i(^EuldKVT4AjQ=Nt;BJv{xh0Xavtn70=5t+x(4OKe4R&oXO#XyHXi4(LrW!L~5LBMS&L9XqDG&^8#"
        "2$3>5qe#4vk=}za62G$yFl<6>^gCfl4cvWz8PdKEF`(dOx}tr%!{*0U6e-I=2G%k=VP1|MeOVZ;+j(lc15A8izT%}jip$D!x"
        "Vx&-Uo+aES6{wN+Ks>PngK!LM2P{6fDY?OD1eyn*YGCGqXQU@!piVjhNE&T2IvfeuKwe+sU`yJVac&FG=YkWJXS=P(OhJohM"
        "m|z8KQ|$Y@Ezyf~AT#Tl5F<dHT%hv?Qsg4{!wYV}u*Sd=hgf?-WvRy4D+G|Wx%<WhSIPs}y5+oofOBZjTz5ge?JmNvV6c0D_"
        "+Mz&a^SdcQ6uB0h+rTEaEHt_BA?wVM3*BF_f;Vu3DE_d(ZWPiFcf@n2OrXzJCn~Ig}wMKKFD~b7LU*=~9(32G`J-Yvn1sMTS"
        "oIBNHu|;~58xee4#oqc8jVya0hgIj?{Vc7_e!xL)e=$XyECaopmt^rve)EZQ!tY+^LW`L#72#CqCSp-~GT#&;^+mO++*vQ<*"
        "}d-biDSXg##Eb&%x)mB!#a3fBkak9ROop7!-3M{4X5`KWYH5`t)$|fDk}P~z4qz1-{#QEKj8SAukhe&KW57lSLi!-l=X)X48"
        "EpnwVm=c#TceX6Wm}#(G*45=0b}5EC23V3a^Ml;f%ZO*4w$Zc%GP@@VN}arIsYl%#4*j3$JGo+yl3+XAs;vXuu$N4oia|^rS"
        "#Av=MvImxIvjf}x1;E`nPTq1y$5f51C`{uTatp~&jBsAnV*;!+b@qo!b81^MfWsn}9Z>4s8@))Y&n(~7z{f~q4?JCu~<t7*("
        "sN~MCe22U!ro)m_Bg>u<QN<;3Z$>>98N&t&80_jQdW?q`FWW<V99^^-OT{l3|mEL43Mqvpbg-z`x8M1^TH3~-*!8KZBwOYcf"
        "HE8OL$Q(N9_w{$`2&;)Cq&h+vF~P9s-B*6ZUw-vAe|+IG3p4y#VD_LpeKK9ClUP?8DrE(oZB67rot}HE4IFGRaIDe5;c4-#E"
        "m5#AKa?)BKRc@9*jJZCf2o2^RvrDNDk)QFewrU!ZINuYXxQO23>b>q1Uk)A=*;k8Zl*t7>AuW}8&6}*1Zv`@va~vb-@f!+-h"
        "1H(w^i)*JygZo#|v5YXeEo!SJ85!jQsvY3i{G1UtU1X0^6s~2Y-5($J)}_WeLX?F+mc??(C|zbU*B>uVGb>Vb9vnSI#OJ+GJ"
        "Jd6Ot22RZHFAbq%S~5nQd}{i{7sH=Nih-FWe}hf=WFLg`A^wVNvM{Dh;gzrc}KUf}4DUu4TSpQ8WNN&0r~8hlM<yA@Zjg@lG"
        "!LL1|e&(KqLPyQ#`AY6}_(i9AprrU144H$&@&ol^o|Cd2nT@dyU4MJ;@&!9o5RJ#qr*#Bh^##1qj4T8{<0>RKk>_J}+Laz&k"
        "BEq`}ZbgJ{7YP0VKly*};GYmiRCOx8#cHYac&a6gyuMPhdh^L!Q%2s#O49m@kWDv8CQR0lKtz*~SaS$9CGj-pMpF>_RVtJtu"
        "*P~*qM1Np_!#Qq{Af!Hr8{HbaQ8*6H~3JcnMjp3<hlV;pzxOdY>{y?Y5IwnGQ)|pMoWDjgKDBAqZL*iB^fihQ%hid1im&EK1"
        "FhLt|SbWR9aSaiQp657R<`h(ryZ*BiWaEiBq_@AdCw$Qn)-Tkz>vX_FB~(tWk2lC4qBo>1-$prOV{a-1Go;INg)uP3)+SWk;"
        "QnO|}T;rc7aJdH}nfM)p)2xYr&vU>dB^EJ*ZbL5d#>QUjTv62t<toEb6x)F-N#mYsZC#@wOrb#vc~Gg$w)jWv%~v*>IED=ym"
        "Ec%g&e^1*e_3BUg-=iAcRTM>psGaid-EL|CXv}8`D-8`A*RDVuvTXtKX&)bC${`ND9*I6jtV&#3_ldkpZ`!=JkO~BWtV1iXf"
        "xHD;R4LtSUtK9$E3mkj>B~HBc8dYoh7-i5iGBoT{>!f*ovvgBMJu6b`Azrb;&IjDuy^H@9d}I)=G)M9HoJ5Ye3><JqvEQa+p"
        "H<7Dj|u+@*`3s@?&MTcEEn5SrC!F@GYBn-*9?L~I|aMSi#Z8CbfyJkQ+ZJC?$@dDpfb{TSY8jICk29A1F;9)e1u*X3>AcT5!"
        "{Lh-7XOPA9?F<zaXMAfpDjhu$pM5R>%mls|d6yQ8q-QtTz&B*AwnC5?E`*&!J)F@@a#MeE*VZG$r^l#}rPLb|R(9fnX>NA4O"
        "5{*Qk__l@515)H1~cY}x>F)KkgP`I4cWOtxkU*%6Z|k$aLCKAN1IFp{i#RCYbO=}7~_Txte-p1KcrxwQN6uU4aPN=8{};L;m"
        "Ui=Y$SR`fMhGQTbtdz>F#Sz+v~j^=1%0!M1}+&|68ebbE`ogT^28Z8gh#<3|sjCrX(%u5eoZ*3w6>*Cn$(6QU0XRB39r)d)1"
        "nLcc-jb?8{96PO1Y%SNZxgv@=i9XCu_M<r^h?&VD6e&FEt~66uoX)(~IfJqH%~!w4*I)ex|NiE8hkZOg{QP=O{9qB=9+}0)3"
        "yrKjRmYa|v)FZJ@!x&#=jNBQvr>&+Gl44gXh|HmX86!<_NL7o%*h=qhyA&`oq7L%-omw|k&2a8-v9H!O_jap4xuR2qH)9$HZ"
        "7U3>T5Suo_Ozdj=lOK_rLlQ55M^;j`gd!J6eNxjNw!3q;*{v0WJ-)8U^;g3M|W9Vl7>VYX%|mszESvz!Av-`@pfk+Bhiu%e3"
        "RLsYh|HEsHbFNpz<D9fOeIO=Hv)D&^xPgWw*()sf~dRi7}B`J*2G20`dafnaDO_Mn@O(CdPsg77YaTM?n#1%l5(NTPyBYcl$"
        "}G-S1L_*ym65GA=&FCA_p7UCF~kRIYR(A3v4xX8Dz=%OVnf;lmMREFI}rTi``6$3rjED;kaS5Kf^HIWMSBr4QXD3Oh$RO3lO"
        "=m-jezA8;qcb8sUwB8g%`I2u>L}QP^*A_*1eH?*y4Ph>K*|e6hYQ2<g6;K;RxGjpL8QH{FnRxc?=S9#7ZY%iRyYSavu&_Fv<"
        "rPtMrc9(OWde&$6FE>5$+`AajyD;lOrZVtXf_nc=rQ?AZ4CC+Cvc$F$S%8<J<dpW*z|OzO{Oc|TQUl}Tn5(UhO*S%&p5#wi)"
        "tiRjR$tECsh%iIFjVN^35}!h`FEr`2#EqEmSSCU|%@=&D`&Jn?LauzvEs0#C!Zv`tSGo?caX!neY7%@4SLdHI7=v2r6{$&%?"
        "3wm;;z=3c?jJ7MErchu1BX{`{LCyoqaJHTHfxg^LTZ_Euu)wP9Iq!O>ep-?5pjIyQ~I`<v)H+QM6Zd}-L9^Wnm;_^<0;s~`R"
        "LRkZaf$f{$mWlO&E4)?wKGKYWk15W<rRr)WSWaYz0S+RfDr~Zyrhu4#{x{R7l)%=2=^Tu!A7i;1=oNtTc$=PwAGzj)cj#Ni+"
        "z9oahwXuW3zewppnQScks^i)1jG)6D@R<hTqv!4zcSd+#H3;tEa+9PXTo$DVRr=v?5QLr-2!=Ld54yPsy)GCk2=5}e6%o2!A"
        "ov`-^4=@bqJ8<#KOt^T7J;rvLhIb+%34Bdb%achCUlyShktaQx35#G#jjuC!xt{I-Wtu8Y9mVulv3&RjFj*}BUYyLk}|B^&&"
        "$=GxFRP~t@olh^e!B+f$-B82mjumefS$*{-1X+HkzfZub|q2EGsF~s@g!fBbJ^+E2P)I{o8j%zzJ?!rkS<Oi1DH|bt<iC{wz"
        "oh=KM@EPtJ+q)J!AWZ5p;YjP&M)(QWc$ak@XdTruoxjAd7?k^PM+Y<I;=Jv$efeA(@YVt<W+{=87;r%s_QX$s})yQx%;rzq%"
        "dGK20USuu(CU-|wg;_iLkr+i}(HQO9CY^V`2`5Cwe^i;{mQm&gSiR1Zc0nAGY#wH&_xy+Np>jtuB{_AhQz}Z`cZJUMM%?0Fa"
        "$|rYYAw}zRDPNz;lJib_&s*p{Z)N$J2Hxk#;+ziy!pkC2R7ZboaN#=~{K5Bm;FXs+@zM)yfATSUkL_pU{f9nvz1JPThl2GbI"
        "M>>E=Qr<&_3#-y(i+QCvtoI?**I9zyWbJXF;^7NEGgwgQ_`T=cV~=ODLmP0kL5s(jt;XQUFjh>+ympZ<3Ba9%l$LEa-=j+uG"
        "{Q8FkDVKg(|rh4!H+5?eI4ULQe_=w=QB2`qv@!y5Lqtco)H!iO}r=!9T%!ypLbL9Od)`WOdO5In>hOTccsBL(TVo`F-B~^Up"
        "uEz(4%m+wk)ru%kYKgVPdORicstWp-*9mFfx7Pzv{9QF-Aq21=8ri$X?_<M(e^qrJ(JPq=Q-C`yc|rzH_kJ5Vki?23{~ycM>"
        "1`i^bn%|8hfCb+$M?BN5vc=<l|FLW^593pK>r{<(`xh0N=XT^NVC@e7fva2SR?X?Da^MYBCFOz=Ol{AG#W<Pe?BiZMQW}8LN"
        "#tJQ~tF#pB?xIlXNvkb`3#WH;^2C9`xclLoFVVYi6)VmxqxB&t3(mM$es(&?p5Dmmr$24{h7<q&*Prvu3+H(9#gjbr+%8Uka"
        "~mh0+RdtCy(~Yplof}Uv-Z9<^emjktcG&tHRO{MJ`%g$2TQ~x?3&Tc&G4hs?1Lj>48?}Ybd;vBxz)wSWz$G8O(i0G3OP&66m"
        "Kf0U~?tq8_KENP=I}R5p~;hXxyAh&4x@4J-wFwmsfJ>JEw;AIUnxmTqy+Gu4PNMty)21V=dkL_p#!^6ZD@w&GHA2vi#7VPhI"
        "CV_phU3a~WlQrD6^I9WFP=@{O5BE;T1`sX3m5PCa{UI!@H;d7>+W<I@w^=7^94zq<{LRW_Ehb8<M_lFYnx-vQyD>O-?BP<qW"
        "Sryi&54k@0e8z<6X@|UuHx>Bbw&lHS9;e|`<O<B+g9D4uT=Gq87DG=Oxh&||EhtTVSp@8r%f?Ext+XaGul2}_BDoY$1s}Zeb"
        ";856&sBH24$7`QmqWstQe#DMyBl}%i))odc&oq_R6o2gMvC^;=ySq=7Yz#Kt6e?sM<OGc%GjtRg`YFVQPr2^jtIdxmtUQ`9r"
        "*Xi5*<;aI5{axxV)dR)BG3eatDN25%Pg~kd1h};H79bpIf;j7#(ml-nElyRpUC#Qcxj-Fd-{7<>cABE`DuRaa2nWUkCYzW!@"
        "9P(;<0P)raWvsOPi`c6?5PF>3>q(S3>&ISe8EGr2la%eUFy2;*m<$oSDI2`0Vn|Tb=*n1CD=ZIR~CC<KTC!Y<kqnipQo=xHg"
        "0A{v1-)<WRPz7>Cn9w#JtV<zy^jBgyc;gA(0%s<fl&GWpVz7D9z;g49#GMn93c+2OS1g;J&;OG3nGX7<^rSX)HF#u5rQl#;i"
        "pgp_reWUbF2XKgx#Tk}|Yv4ORZ*g5`G|FAvZ!<~2k@H6xk31}TDgV(TNT0LW9qF8h0H1iJZr}x3*pLtVd?cw#5_7-Db;Sg)!"
        "@9_AXSiU*a$Yafkl0i7&)Un&9<H0&Tm)cS}K0SWWAXKVGVUvyI!t4w#v?S1(<VBCkmu`~}ota?+89&ZQ?BQRP+8?+Lf_oU3+"
        "aUC01P&Mkxd)~4aaeSd$y55=R@X-8NrB+jLF_>{2cg#mUnau42yQimZWjn{GQ9I+wm1yzaYV4w7Qx=Sc<!+ot_qPrX2$v8P>"
        "sQ^^`bOjB>6HgoM~DSECRs|;LNr)G@H~cG)?C0oOqs?lgz0Z32e7Tu+?c~S>AwA=t}Wsvm=^&s^e%+^`kk-m*xat=B9@*FU_"
        "Cr&KN2C$NjjyCXRbu2{`2=aA|#5G5uOE&ez_1gExQoCKq45gt<45jOFRH9j#&U$!Zp!w$gd3m<12l@;}#UwQ#HR7e3(q4`1X"
        "hp6AH3eH{3113SK3&!RIHmOR=*-pYK+mX}~zl#6|?iDFwAM!gpqvN6=E$KX<r!C~;iWf(_?$(My$GRnfoW7kZgI>8Tneh{`S"
        "U#vP0iZq_gZqA{4NjA1+xj2^;P_?Xx+~xUXt;nNzeJS}{OKCgb#G-Sx?0tF(@ADk*{`Q4ocix9PufP8W38iW13K9mdUFqyuc"
        "*Gm2?O!crOfEfszjRY&#lcVCRM~#t4jNZ9(6eQ}xb}aCEBn{;!-Ks%*c8X*ws_7?H%Mi?N9zoOrMWxY{fs4pa5pyD2+lXBbG"
        "{{k`DR}hm;;$@n8dVLf9W;*tD~t3A0Zjsj~j$(G2YCK@x`g~pg`lrJ@clsqHU(QHvb2No)idfK4K5LIS9Qj_%aaQMR2Pkbh|"
        ")sli}STac^xRdmG}UVLton2Lf$wvNv;6{h1jvm5T6@l<Ox@5IBayh!BbrB1NzW1UG>5JJ&KhP050^$((L>8-*mvDD1FaH46E"
        "m%uVwd_{KWbTPizq_mitqj-pySfzAvWUFKlsrTVZSbqe!Sr%G9p^UOh1D#uWu@}#fzno&rYmPe?=K(JLyxHF1SXC(4kBk~$8"
        "%6c{VYqH2+k~u8n`*$C{#e?5o#J+D$r}tzr{THfeJL#Zgbp}<NtOVCa5?P`pH$H?+{Uj2z1BtZgNzD#mnJtQYN}^bjBcsjaL"
        "tDBZ9T`DbG-D_Z_aHw*g}y{hVu6ZW<#?(iCX**0Ns-!vLiKp^)f0#_PDW)_5jsPMd1Dc&_vBKsr;?)nN~{}lS$e_3Jr~=C<+"
        ";Dzc>3)(IrZ90+#w6&j_@#2XEuH2O%=ia9sc|_$J@=4LD*NLm0BI_u&LPNj2<Y{wMGqQ{#fOAake>~v#p8JXQ=zevQsvSN`<"
        "HNn!~PGDnsv<`o1?ACP|vdZ4gT39$4h#sg#W(P3<MF*XKa!Nr7N!AoidekI?IaF9YFS1h+Cmw+jR}5#D>A&CXb<A7Foxf}S)"
        "V7H0-YLw?+u1ucmKQ>n|1zWn#A-{ZX>KF7abxgvr_Aov3O{FiS?G4!nmHZm(+Mz`6AQ_aa-Zb`VVQJCizV<unPO+i#C$55#p"
        "CuKd(P7b9lHITWfzS6+1o)mAXkLO%dkkqd(Pwm0V7Uy8RrZ;AysZ^pbk&{%Zm7c3+#NuBQDfKVTTT+5;X%)Zt>+mb>{R6La{"
        "Q0>Y{C*=nr*c_%)<Wy?8j9BDk+(V@rAvXaLP3miGD(rXBxOY4m#ZM#qG!`gGxwH6uqfGw#o58MrA}c^syAhdJEXEdLvj$Z+B"
        "lS@8cfEi6zL|A@4k5z;Z3%D0{NOLB&3I-oe_s$bvV|(TpUZ1aP=lrySSM8jm0c@#LB`mpDx1|+<JWdtv9&v&KrDHAHm&GdgA"
        "J9S@F;@7Hr!ruJ0G*RC6AWHyb$7pk}XAE0y*hv@1E}iXO}Waz=Pcnc-)fGkB~movsugI?{r1={zY{4h-RP4==RJM^d4gz|7c"
        "*%uSpm8H6g8r_}%5q8?9%N*ILCgV2)#!O%eLK{pPe*9BiD!n+7=b%bsg2yPO8{mHl4>5Ab{eGL6YZo%SDOZ*f`c({$&tXOX<"
        "<zuA}_%Hi+6$pk4r;cpn$)g+D+E((ZVO-ZU3hrS?(+wWXjPu5#9OxnE9!OXp<14i{SW&2CU8$NS8G+JG6!*8>Rf_QxD&0omS"
        "_V*|C6&00AmU8{WM&2vRTMzNyd?CUDa3bWu>FZ$9DZyszxms*hE2SG@Zn3`_pSLHf4PHY=ki#5x|HJncna6#65o|VK!b{e#w"
        "ZdD<H<Ao6IT{abh(xTCwC2=gXxLhtS^$Y)fUNSn_e1#=Kg%_&JCd@HI(dp8U8jIVJ;2PRT^TeBG8trB(WT6(W0wR6Y9>onw3"
        "mkO*FQ=U}mIGB|mB;*+vi2iUTNHl||vY6c#^hq3`~tVRQa(N51~nYaD&yyX^VSGd%d>4_S5YG*wIIQ{B@kuIm@%?CgA=m=ne"
        "2nGrlXE1pX&$y{km;z*5t&>+-AjKQTG#bX^goNtO}ep&$Sra-DSqbZk<8GM~Pd%Qy9#f;d=bR<o_Y7jgqQw<n|Or<agp9i5Q"
        "1%jc0*n@5yLaz(H41{+P3>SoM7YJ?={N!6wFI0DMtu6?oJ1vm*)PX@i?&q`Orcj{}Mob{Mku;bzQkm}D%s^Vx{8^A1%=wvSo"
        "}3fI=_a>P&<z@ePV-cnlO|FX_HWo!V<-(DL#cASw28UD#dc`Mv86hZeGSR1EL2E?yWHiz?hGKeQRr>08;o7MIgTQQC)vueR4"
        "FH7PM(5gO#x-=?bK`<p8e>4`PUb@|D|^Jz0|~_hfC>w*hNWS0{QFnNM4kVPmPR3tA;||Bno1EC~PtjX^Un1slC_4al8+Gg<)"
        ")SM02lA$Na>}bR`XxP%p|*Q<ASHs5FdVyN+;M6k)CyLaYY-3*`jcBM5cs2yaLtuqKK4s#sjbT4v^lV@vR-AbKJhMSfKE=ab)"
        "`&XSXMRz6riEU(4w!Z+S}l?Pw>0ViI5k%xZ#BNiP$M(KhsY#lA)x_&_h41$3tW*fQOn!=;AlR4EC%Z8G$LE%3m+LM+TFD}eU"
        "<KnD%>E=nB$&bb;4{D<)f65?CkDEeA(m+YCMKx9!gntsDCk29`f!Kp?973-Pz6^wS5eyfEZWjn{61?>tj?YZyTx$xOE7g(#>"
        "o5gg%dq;$h{;5t2n08Z8C5x0Q*<<@g)_(G&(bt+&do^S+q2^&qu>@`Tb<F8QE>O`>`D)zSavr>vawjTlPOn?qD(nfG72t@C%"
        "fyD+3PaWmlr~J+EhByf~3vQrk==wRUK07e)#iO=qfQ&8a$SA{X~lN-XzEQVxL<^=|T(DD;s#9cZXe^zw_VUWWyCZ_de6bkN^"
        "BVUi$5~*>JIo&eOFle5`@ylXiNJ){{{sBOzaY-S^*?A!lWNI6JD1>~<PinCe4MRxs7-yK$)|vSC^CXP&pp6;2dZEm~XR;A_g"
        "A$)uKrQQ4YGeODgS)@IWEkd-A5%^r5=|90f-Z@<ck*M3O<#dEAae}?WO2bp(pHys=L#r6GyxDCRUIYzFurf{h(os-iN*lp9%"
        "5IGK~-b*^RIAhr1h~ZLOnv@yj?rGee6-0Zg4_#T|g9gD8HUg_^Jk#SQ)1E90!WTv8Nr7N!AoidehtTVSF9YFS1j7ZP+XaG~1"
        "V8-`PPL}-cy~J6tQtC#2foSu$cVX1355|82>vyk+1|@cQxJ>I-kh41#?x~WINg-=F{2R7+%!LCC;O4=a|b5BuTdiRq}*Mart"
        "zRs?S(@#p1p3PP!mmGevo7oI@1E^F$J<LTS>DinCeu2rl*8qS9xJmPM{_^m=FK*{$NbM|KZPh^~1NYt*OJcs$p2g`s=@amQ|"
        "<itaxDB;QQMAKo6_VJ6UorpC#wZSpMiNRCXB=6~^nn_x1!|?kQAough)XVx>%i7PBu^iV;*scyVCu{LegRrCn77S12)9lLlX"
        "-ERMm)t{{6|2}SElux>Q5{8R}WA8H&{=l*u($+zF&p`X0W++&BCf9wbg9yrQ^qx<PQv{zi;FUUs*;nJK$9&b(K-1ImO)*7U;"
        "T=&frd&GDtdvdQUmUA-`I6d7+kJ*n7a{vo-!|2SsmLb%r8A-L`F4_{OGCw1P_9TB{5WWCHPYMJ>1F;9)c!XXT+)RXb5eyfEZ"
        "Wjn{5`TN+8BWeh<Z?$U_f{(DNSH*AIp9-9EHlhg1d2d#gL(AG7N(hHQaSEJvom?BB}K{r+HQ+rYjxzHQD`-XV)FktO#UM%QF"
        "~LM97~aEJQeCml2LGH0PU_Z4jKjbpK;$%ac_K`sXolj45rl_PD4x}MLK`F8Y?~(&u{+W9m-eMP_oR*&;I<*u!;Ad{QUduKD("
        "S_mv;}or_)dDVgIEy9DbsYeV6*!b7?a*i(ELnt}jkk<;mDy94-luUDa_?n~9|*GOVhRk~rSKrsp%y*Mdz;DDQMIeet!-7+3c"
        "UihHbd?VZn}1HJU$zl0-Ctl{A&cMO~Jemmp7sq)|(FR}9CSt(m`{{8pSxqk;eVsPOX=A)9{EAF!1<~W|56UX_sG&)kIQV~9a"
        "I@M@)xT4u<kL2Q<WX?4wNjFZK(*mfHeFdv})Sy8))sn&4&K&9a^hggDWGjS0_yPz$DG&?|#2$3x5qe#4GZEfJFkBG2T_Ctgx"
        "Q&=QfS&A3WoM;AnlSC2MD6}o_ah@#rtlC(Od$9daOU7<8b4+fuC%6J?b)een=_K$ykNRbe#}nsC)NKeB>LV(R_J(4K_kcx8%"
        "McnqBKc<S3@$pYK<(<4`H5Zz$i2)`O;$YqeeRxOZX@%v{QNG>u3IM9Dl$E{NgV^7qR}oIM<fRef9{pIHK5Bm&D#`16!)2v1>"
        "+CrJcy$)!pKp2?lZBR5|?Oe{$@lA9C~u&q>*mwd?w5>|G?*$rofG^T)vDmY9Lk-dP6DwVG*5^rbTNZt9hz+2t~Dpe~N{bCP("
        "xC!fyDQ08O=W7m$ROg>`JAY7c2$P;tT9H=+anmC#ElwfJtp)d&l970bD1VaO{2i<stUKiYI2=5{o3JBdU5Zol(M(ko+GGFgX"
        "VOOP0GGeXqlY|iy2yOx=_pD`lnvBJ1{+yhZE=`GlupwG93imp+tSStVVsTE2AK4*ylHz+OsXik}^!*wsK3}0yIi4ELShiFf*"
        "->Ydh9oV_@MmFq0Q1wQ(2_ElnTbA>E4?Vt1@hK&Ul(!wPv92Edny#Pq<Ayi=tW;vFblH-u_*7RLNkHgE4##b6%69OsdC^4&l"
        "25Oi_U2ydv1r6ExB;#R<TaL0Q~8F&NSyq#^BM`1g^BiaB+Gx_f1P;dhArnWMipUk7c_fnjOw4R+=ZVIK_)<?RaeZ34_Mqqhq"
        "ak0;^I-Ge2oO9m)Q*B>G92KjlhKsfTB#a-z6ip97&M1%jc0*n@67Laz&MHH3E&eAx)yE)d*A+(zv5j2ND1jpe@DNba>oa*xd"
        "*jF>=h6BsZGVJuDalX`YuX-nYjtOR!1wQRAdS)Lm}N8&_gCr-iadk3k$|3;ecUBpkhgQUrKP_6f(DQY}B>J!*rYhZbP7(FIm"
        "Iuj?eIAf|bc&0wamjdNvOqyVxed2<M<9~uP?V0SXRAJGK#HJX<LQ??UW*;hKcS>0=f3Hua;P%6PQ|0K(-{-3aJ!9fyh^}+dc"
        "j^IF9oa9|$rt26cNGt}Wk_YbPt1(s!ZZWBYGRp@G?gmd1RA3}*yV^}o5RRFvkzV7Kq_S8D3^JD!W<l|Qqr5{!~9fF7N-Z$k`"
        "zpHQUFyd56b1^sEG-}tP2v?>vJIVq(Cq<5PQ&#N9c9It%mR}f}w!W?E=9~f;XPw?3_fdv?p`aoq6Ciu*nj|+|*ARv5atG!~}"
        "vH&B?v}%t#AknaPJUvrJrRi{nING~23F?5mGqXH69Q>f_ktFwkNSWJa<-ML~B{EFUYCoNaX_v7<JYxv5@src7jhy1#U|dm2|"
        "Mzd}`nCp#9*60!RQIp3Pe_9~S$1g%Ojj^){M7G(NUDZfh+$A>qF@^-;BJ{nx;otsHuK`!a-Ei5^HnBM)n#5%b_Ji5G=E3GM<"
        "n`U62D~gr`FD%;e)J08{48nH1k$Gvpbee;&8U&9)b8vjNna5_vaAuZ)lQW}On;(SD-2++WNr`MMRZ%|TI{gy}Jt+_j4a6RF;"
        "}LpYaH}D_i(n`rbh|+CFNSxX<H)omPFx)Tw6ZvqH5DqlOjGGH`_mME)rg7G7J=Y~^YGq*44{vU!sG36oNS6`r!9j0jWO)5jp"
        "9IkjP%WRr`d<rWFK7WF_eYhg;PD6eGSPRYK)~jc|2Wdlcipr?xQ_5fPCdx98p26?U*5A_X~2dHBIUnU7;OCy}^h54e9J@OvV"
        "v0hEk;m2iGkS=U6bvM>kbYy!sNSUw?&7S1!@}&{6sh?G@|f2Jvw3bS`(Mb76LZG>EV@-V1xg7#gA`u-k5s%6i>5liSlnq)eV"
        "t`8dfO>~!cjF)M}3GopB;C6)^<F|5gRm!^ACtehaVODNJ#5!dOTK<G(<U}zxrpc{|S>w;Si;avnn38C8sf`2i5@GAFK$FScO"
        "#p;3(I#b+YV=5hKSB+Slk7UG3jH0wfAh^*yw08s3%rcgy`Ecs0Q8+y-o*fn?_f*JPp6$zm)Jd!<31??r99tZQflbd8$fB$e&"
        "UR#Rp);NBPA%K(Vp*0KCJpcEObfyp>w{D0!`5zL6uv0uW+k)Ns+2OSYNNc_Rh`Jat~hF<y(v_Ba$x-uagGIpJo~fvIP&uI?E"
        "3DvIq}j9Y`t=sWyg=O`o05Vo!lTET-wN`?raWLN6`>Dp2fLgY_P_#xhhinf7|R)%rynjY6_uDIhJzOfI-;fjO6T`c)s2e$I|"
        "4{EHiu38an}tY7(W&@l?r2ldl#xp8pwyo)id%24WAo@d&*xxYZEeMKF{Qx?Ldn7xVj9pJ97V90zKR^cTtKO7W)K>^o@0rpLR"
        "D*myEz<3zv+1UDGBQK&bC)0ynSiCGCe))LFZ)1ukuP_o0Wr8h5>j<g`U&Hn7EHL%AOHBhFO=0|s;2N!0>a%oNy2OL`V*BI!_"
        "4WuV|l4KStmE$N<da%5;R>bZX<U&gZ+seWzSB{s;0~ecv=r#pN<<-S%FCmTvpWs_>{)7i!eSt$SJjdbZzsJh6r?4zvh;!jwu"
        "}*Ff4=$<ZQdb(g9Z^yl?y{l?_S7Y^y-dwvM+Cc_(R8K+(3&RyghANvh~)h2IG$>aqbGGD^U{5#7BQ9TNmMAtVwI1iP$dk)KZ"
        "DSd0>RKg>_Imkq1Oes8p68>h7v-z3k3fnuAJD#sa4bY*5*cb+9TOh9m9%(a5_?^N+P7gJ<umTaL|b5hTO?wS1z-xd9>AAMDP"
        "d%H-OW7*3x7Sm-=mPC|9$&R3;7L+T)63dv(-6Oqv6(8ig2kx?-fEG9Nbzk2NQ;-=Sq+?SN63chx9Z6r(6njH9pBCF1o9a=tB"
        ">omLGN-6U*kPZpR1nP(26TsD%j2ru@pTP)78V32RV{u)PK_)m_#^h54{`2~88AEkWRd@Nn9Vx8O|9$f6;QhO3RZCc7yp7a)L"
        "*yS*=&#L2CZ3KrK5}0M2%=Cm{N>y%yFy<2m;mOtnx>F}hH=UbeCR3%HfJHHeO2ugMRidQ#^C0x3Krplrd(e$X=yk!ZhVU+ep"
        "@h)w0>QtCukTpGh4u`-(UHt9tCpS4Se6&aXixQFZhC<9*q-K3L(CMZbh^$kg<{z#3bj)yi<67s5eRMoXLhe;nkk$vlQ&%^U%"
        "FGK(w7&;&T1pu9MLS#52G{Hhn_Sa$tY}h#Y;nF+<iHFK4BE}($81q1~WHhiu7}fas(yHF)SBG;R|!9A%%5CAyjHTv8u;OMyx"
        "wC46AZ9<ytTHt)4H=v0#w;MGNuGNoV(Wo{@SSAAIpScK`d=IrPM1Vx8O|9$Hq-6P-!yv8t(3dD2&;Vuw}7!J1euv?g(~H4B$"
        "w48@_Nt{Q|<g9gDp;PuJYB<80~kZ#h<i1wsPF<!d4;?5GvQ~8SP^f?fEQXm*wh&|}WBlNo9Rzr9f!B9fzc7fmq^5HLE<>&u#"
        "kw1L<VZPB<!<nW8PE1Q=x6{b(+64NF6p|=$mrQr1`_i2e$c%)kl*vX@q4vP4^CDj{fr6-D5j+CH4dC?d^-N2XGcVnbj+80PP"
        "xWDGW+1z3VkNV%szAov)Tt~mc}p2S14bd_Iz}N<+Wc1Jh7K47cd6x|Q4poQUzB^D@vO=ZrbvD_E}bU}(}S3s5lXGjL%KnApu"
        "b0)W5FPWP1Ctkr{-I~|1XZe@*~c@_ZFvL{}GS8@SIpDH;4z8OylVeGdrtf)Wn3ay-Lr04jB(lPhv}{k~QVwR4VVnp_?FmHZI"
        "Q!8R*qn8^`H6i9FSu#=?{dw3>ZsGEBiHA4j2T6lLmB6h--q>+}y0dQu=5x`;jK#v}B);8sI;7r{_M=yrkN2J-W7o#ug#A|7m"
        "v<B(m;k=hvUbtbaSF;FtNqDV$(>OfD_uGA^?nEhx;^2Hh9Aq}Un=_XU6nMiqDxCkDB;QzOG9?)5rXaDE5eH9S0H`zPSlf6mu"
        "WG}M!B%2Yk_W}ZnV5N+rAbUd+Kp;Skgn~j_D>y+QZf#YpRebf;YHhXs{Lk-B|LXDoR~fN}<o=v<A2^(x6Q1jS?%#EN@82~>f"
        "TP<UU{<&@3*)WntBv7cWhlM#B3YN~$@+XxF-S(462Ge=P`u&ZT;xkrxP>^Qict7<r9Y2Uh0v|h7h+;zjI|ijr3~XL_R=BS(~"
        "w`Z&XMQ!CRtk?!Y`8TDE853j-LVT;ifc%PGg?00cCzB^sSQRtdg&3UbzC7oOC*ScC+NjA=W&0k_R4rgv|p-<o9HRICgIxgLT"
        "oY&vIgxml5l8+}T&*!J#S*3qy=((&&@pGLdwLiC+l=Wo^j!<XH7|PS=GoKU9~-h-u96GbYzr5eQSr^fVyV$5QUo4<O@7iDdL"
        "5ebC4w<8{fchSV;S(S(fKC6W>3oyU)|w>F;Rbz$r)_ZJ6iQ;DAlL^c-tb5HW{u(S3^rIgTwwlEV>>Qdk`i2`>+QSOrMszX_X"
        "N**4GWCVD0&pKKXJ?PTta-celWAlROnXM6nWww?0i$O9<Hqf>rAGYSJ*jnTz%74Ep6dtY)p*>JroY(d!OCcm0BJ4=9xs3vE6"
        "CUWSl;`y(SzDrEd8!?aF}9+A>ih_$ceEu9K_=8k+R?x6?r~}3)6X1Z;PM)doL|X_%fI4(|Mlj$w8OXg?W?cw>$hHGf~^&keZ"
        "8?yNg}<YnX;}nX`d0|-0CU@>%-ZR=SY#|1XiTDuxqY{O~un$7-2z6xG8z+DP(+0AZ#u69v;F~7s>*SuIT@+2n401H(8}cg2Q"
        "C8JWb?2{Qxqal#B+X5BmQjebC4w<8{fchSV;S(S(fKC6W<DDVyG19m}sP19)imbk^s%vcABbr8DeVp5j7xw57<bS`cS7EXX1"
        "(=!mptVZ0;rliaEB)}z?lkQokl(p^)`(#2i!5J@CAz~jgJdF#2~bMpR9(U<f7BvUqItLP~UWK+Hu8w<SHG&6t|X|60yRr8Ak"
        "JNB0O(l;xB`Qax2k5ITL#+)U|PGV5kTz^BVLv6&xNx6?PtE;nl;miOh4))6PdV{Ph4P|AfgXj~jWW01}^hJ4fQ-}#QVU`?ua"
        "LKr`?U%gGUwN6{r<Snml{sv`RLPzTm3+V}<H`=-#ksfM<mg+kG0ESD3Fg!An^{O<cNc{%4bnb0$+o%#PPc^9Kg*Ld4Z)nK^5"
        "b|*91Z@ulzZt?pw^~6+(w93rR__e%hchFpF)pekx=Byv6?_m)rWm05N7$AlI^TZii@`B0YB42hkQ33B3)$$(03u@Ny$%%^g-"
        "W`^g$zsjMpW%DpI>hMguZ#mq>mDKDqEPyKABtoaakVkvI3}__DDmkhb7yGzXi}qA{W^!kDH|Qx+z;F+WDlk_1<_lm)P%EQnl"
        "}iDE#7GSDJJtwp?t98@8Z+z3h2)ns~_vnJO|42(Hm?L&8%5$$1?;$mb=aRBQI0%-~{Bi;Ho%3N;ecxxh$b|o`kV<3b=XVBL|"
        "VMl2Y8!N(S2(=*7;pbvXd}F8;jX~3xH{F&LH*-QA&G_VvOY+R#0KY2MaDS?;2#l3}sLi3~)CZYR<UEl?$2;j;vuNDd^{=15#"
        "-mTKXV1A#=J(~&b|jm`B|#M48^ZHfWdB};-~RD+4!!mQeM1-7^Zaux*xyTbcL#-SjnY0h$-(+q&Q^PKs>YYW8h=jK1aP7yiu"
        "oENN?h)s#C0ld5jH}|W;stK*J1L%Gk$zTW~Cw!`sVm@v`)j47;}*^S>ZR0Oc!0!oVCev)gxCml>*m0iBTEL{rV1MJSq99kUr"
        ">#kv?eTkny_YRz+$T$!I{v?Gnid^2K{^!aJAv<kV&!stKpR(x1)6-mJ>==D|E4QU1~uX(is2)o84!4Y#2&(q0Vx=}uC!rX-Z"
        "^G<ULHwMcc+BEwlnyd_I;lY=TGk{h8gz=|Bp3H&m_mZSC29BWBrQJgJp5vD9naT0^Ll)jx^p{7)*CsX07#lZZ0jx@y69jwE$"
        "85aB^-i(K9HT<SMfvpu9)>TA`9>zt^w^QbH8})&@Gz1w?sj(o#$C8X-H(vhzfIPD|z<pWXtV*$^BU~8*X-89pjd(sLT2COwL"
        "!VvuwT>IRe$1cfd43^lpDv?ye;N(@v&mi^N#cTFhCaGDZtU=VD3>Y+U%t%#7cbNE!bKJy+Al6uX12;pm7ArnHj&5X`f;LmI>"
        "+ln#AV5@VmJ1bdhu{g1bgR(itKP@xYjoX!nPtmArLkdd2-JT3)+LUXq;|9Q<yaseilL?WIAe-?q*1)T9+I*ZKBmuAbcAcPfC"
        "7jq!0RGqz@W7WV|l9Rgv07G8&L^yF@aA?Ch>&cV#?>=V&-s;m^hbcRFK-2bwL6Fc-c4l)hFKzDA@vOeMobpFA%E@;r3ORcn!"
        "_(h-?e87dtzUG&LS8Is|kLz1f$ViL*q5Fg+{uFo`f*Cz64XDXYsoVh#9kWP&Wt)a$rMVrtVZcJ;mDGTGxX^%9aGtQRT0fyu_"
        "-o|W?pRvCtn3HW$9G>e(Z?P9!ihRj){F%sryuZMYBh5)1sf%Dsi8ouz{pn6}5ktA6Z6}fIYe}lF4ORK+^6dTq7mn^=b8RMlZ"
        "Q0ZZ=&@vm-EiO$YC(~^4l_OU$nnr4+V&3Oopnj_vL-Xie@xr;%%vXw@cuT|pD$tkg$l~nhf%yCk+^$<$y$|8?fQD|-n?{7+u"
        "&OGosup2$`FeW9iaQ6eayapHF*m<C~lFLDmTmF#sp4R`*Er^kij}X`pdm}FjviiS)QW*=E2$sks(<ZWlDz2o#cH}AQbqrp~#"
        "2!D0A8(&1eiUqcPl;a{pn0kmaaFhMPX=uG(a~YZI$7fRC@pJ^KbSo|OEQNFQ`<NFQ|b$ar0HD<ZXvWV9jUc8O#Jd3bRdz2$*"
        "CRN}?X0(X9u<H>?}8y3b}(;8t$L%13B5f;q$H6qhtDp{Upr1)5p;%h;grztrqU9w$tC~z|(&29==PC8_$bV+uTgDNDF>mkw4"
        "S(J+%YtP_Ba~%6C0$8lkr(I)AYq$v=kw!E|not*}Ph+?twITZA4R%eq1$nC5DN#+}SZgeUO`#mA^kZ|biZ!|3q}%>n4BuLr<"
        "H3=pI1bMBXH~jAn~J=cA7@LZ(`0fz3`M!xtOzyPp`P;W{s1rZujXi77>BDv=n6BYJ<^)iC|hbn%*k?^Os0ztx$b(TI!-26tw"
        "(`}IWxv^Z@<5Cg{^06*zjyITZW3+I#f%_QeQGwr4jqf1QJ(g;au*GXKCP=wZXOW_#3Zt;PM4pc5Y+QzFwL(Z6tp|2PMt&Qsq"
        "Y3+nm9}^`WAK_f(A^kJb4zSmn*hn&~{!5XqiW4|bJ$vaZOTwlE{=!={nvs!fHvmKbcP3^LqW63DuuK)T~?Y1SCiq_GegY_kH"
        ")$aT>r+eur*JDDm2($xkc11R2ZBH<2ta^L=qj3*^O719S?JJJW;JThLF+=@u;A{i~nxLqO{K`sv-;GGjYS(d2gfiwpmNVR5N"
        "j*6Apo-B&9r!m-&_BcDL!!0QG)~3?Wh-}BnqL<*JnnLbwEMq}g5_zurq}kp{k%tMz-ln8EP9@vZh;%O#`q$sZiQWyI*tebIJ"
        "zE%jXpcNdW1I)u^H|rM#^tk*$i4m^_~0FQ?{&U-`x2kN@g$$W`UeWUO(}P~lP%>T9H@z6RfZeYK03?`Hlra@=`S~p=2)eDfh"
        "kRqmNbT2Q5|B*ybvq$Ra3~dn}E`*?vaKN2AZN+neNKsbU#v@b;)x#WO;@gy_FgU>LXa5<<6=cAKGIbM5d(ZKc}9`tiWlsXKM"
        "K3y+88z_uu4;_h04ntACVx`7NIAxr@`y!JKN;(4jFDdsH>ulnOrsioK1=a@8kGJ(V2QRPtQ3$#u~qQEfh^?KopuAW18yleSb"
        "t`syIU7X}e`Zz3~RB@?<N8mm$j#@UWz+6LFcv9ssce)jh)-rvWf-X7}Kt)-x=oubD2ac`R&<xoQ$kJJT=QeI{Krp8x@g~#ec"
        "7_1LxXR#NXO1)WA=tf(lg=hhj<8HuA)g+Pmv%SQJ%|*VfFP+Y^Bzrm{%xKh@&>UgSTz?ZWtSj4TD!DG&WU2IoKv2$hy8V9>Z"
        "hqUi-!~agN=5_H2VEP|2VEaBUYCp&q;~m!<Q>L;4jH#gBqK;~QvxR%Lz&~IL%P)jX8TR0KFpL>jTs9fY{a07ieM8`ohOmzG)"
        "WAdDD*HO%)#iZ!|>dxBc!<+k*hK$%U+8DWk7|y9%=4+<oTNkL6)jEB-_h|Oiv4Dxc_I$sRy54$FZ}kx%%mw;`hDrmnZ0dawP"
        "-LY~<sAy(j){;K_{~Ie!oR=kKNexfPr|x0x^ai#+Hz0spwd{`x2e8sqr$(}U8M-$SUa0clQ#l=@rJmgFN!$J!$t#3c75iwVS"
        "<OrTIHiFDH?&h`$fq8ynQYDs;xEd?IhqR*U?S)ueG&i61DEex_9C$g?AL}d0nkncsN^?#A>q)on`6)BEWs0lEnBh*9;q{(*C"
        "5<|I4d`!r3Hze8ScG}`xDDyU;F2;itcT>{b4asoRBgNgA1ds6(*j)?H?!Aw}1`VfLqi7B`qTJ7fEQdSDahgPqN?T+Fq`OTOO"
        "9_(GUG<1@AKNxezHbIIei=>Dk|a{sBoK3N0yCD!lC(UGq<f>Vo9TpgzRWJ$bMho@+c&dt?;aNS_AqzVN(vTsQrzA=?rn3u>|"
        "0RC!BQ2E*7%BbrrML!HJ+TP3u3S~nEp9_>?rhNX`CesVk~Kin#N2oU2?pPMBmLk^%Nlx*5$d<9c3zhrajV(rcfiABg|=vux7"
        "TuiMU8n1cD+IvQ)ZXW&Y&+d$?=9#)$w2Q<g347?*oEmg7mut%LMI*M{^#*N2SPM<-J2Uq4d2d^hqA<3EFp+a*6LAMq~d{&a*"
        "hukIaQukGe{uWjS^FKy%8(Ec&8*?ju-8~lHM_%>X*#L<p4jyHu-;%`l~ixCNGBW8!%h+b=L8Y^lvHdF+dlcm<CBybw3YF#3n"
        "4e)dNx+Lq&KtEBQHp~ohBgXu8(w(P}>8edpur-DL)5udR;>>^yCnM48D%nMsFW<cUquTUCUggmFP98en#+83u;Qi0v=Iu|<v"
        "j0*Y`=9CLQ?ByA{0|47yoWuPOV~YB#NJD@IC}0b{?0pNV!wY%j@5*7rZ$ZCpOjAVyZF}!uaT-UCf#N-Rlye2M_AJqWlxL7ip"
        "FTCuLOc}si6!J%vMdNGRR2uCY~E?M231YDQazTCezfq!w$<~qWHP{XGgPXb`&cLrjuzuarkYuT8nI_+l5eQ4Vy+=sD%&&c}{"
        "nTo{Gvj&3C$;`ss#Z@JyY?f>isTi$0&34nG%Vze<~gpW1Gti8uQ<vcD#VqiyLdN^qtr%7Ic3Z3<nrNOzb_x|5c87N(1(D}v*"
        "aIFB)B!@u(Z&%Sk>r>;IiLvI$1hYLtv9z(+FG-8*hlC&a{S=$q-+?I)JnHr~JfA&7{5WSB+H0Eq^tsH#jNji3JrFF|@7VOwT"
        "<GOVebazpC?_J~8CO68FwiN!*pp@|j@JMY419c%H14#LEpdpNXbEb<@T_tN=DK}T1wb{;-hGP}A9y!i;2!Wuiu5dFJ#M;snK"
        "8=QOb6TS8Xo#>ACB2H^&2rWjLSa}S7>Ux}H2YyOoai`(TwiOpE^8a}dpMrr$<fGo&@9)3^g-8;^g-8-jMqmeQtRIsQoDRV@("
        "$z2N5<`vAC-^!6Mg5p=($|W?x9+Cy*Q8EFI3Wdp_)Ty7xCFYU%jO_oX@V%)09AeQxrM&KO@dgpG37K=_*rEn(~jgF7VNnw|M"
        "H;hbZ*76Xh-y-nwL~^~iS6BHM8a`5s2>TG9T!c8F6OinnQbp2p<)T9V_UN13}WdCKq=J8e-?UF>g8nwu$cYAYT;dT2!K`qI^"
        "Bx%|-}mp?wi^B<hx;$IKbGt|JQXJ+x_M|-*S@c?Jv-NK%sx$Hhak5@h&;Drx=L*MxhcD`7~_Ls`UpL?He;Ov!yJp1R<41IW<"
        "i|_XH-e<!C_S1j9%c~zf#!DanhM|woaQTxn41F@l#Si)!dgtqh|0`Et;*C#E^ZJLsy`{f1H^ZUYC{ERf@%~c-<JJb>#qk|$M"
        "P|)xjUBatrgTPG(H3JtWArr9dpO_zHVR#J$aI`Urt?H*dQKJnh#NJAw1*qhsr2cbKJ3(#;7iH=QF;)Uc^J_d>qLEsl_<|uoL"
        "IhESM--FbknCf(pHqGwMAIb5oJSrq%AF>X0(Kwi1S{rF{3HSkOdLObcPy;|JVFDYnsE%M9G^XB$Ple%0-U=mD#x5*TbFJ9Ip"
        "zZBgBkyjU83KCX~8qiL8J!PaP@)jOmDT5~YF#?)uF1G!`YS%5zY8&MH0rVr?fA>#Rezw<US*mc*-Xeev}<@3QnjG4l_mu>a*"
        "2cD~d`%IYu@S0xg^GKHiSq1-iC&eG%6xX)5yU*?Bxp*QZi)9HKc@GbxOuZMfqKfsdp53;Cl7u~(PnYnl|xt(2PwzreLpq;|S"
        "9TavpQoFcoT-oJjIMp7@V^uypS{um2wHkWo2GcVqh_xBEtj)4#MXD`Jk{rY(Np+AJ#h%(<34(8~C2_WNM_bVmY011mV{xX-J"
        "oPB{(5J}VfI_ta`D%S~owdku9v<wfEamU{PRd2g6p>L`8DY=*`E$nX{*Co`@>XE1YnJOp`k-q^`k-q^#_OXCsr7FRsa>uQd5"
        "7`iBja|-i1N2D-{q4p-{3EQ`y+3C_A>AB6g!@%Ve5r*HeM>_!J(OKxLiCOFh9}7mA^g1)z9DLgTMcY55;<&5C8EhpYy>j@g?"
        "A+H`rbs%i)GN3Y;dBq&6eo)sh*m=FD(2;m?<!5TE0jfj&y3yqFi`#>@Z<QdLUXpf-srQ)1NS+`qW#dp~cqvmVJF#$v@d>XPJ"
        "YNQ$dIDQZKKT#ZRp>x(jK<@d+AS#zep@22f{l@}QtdXNK`>e%*l3B8x9+4o`t>z^xS^X1v>8meUP#W`#`m(PX^#cX*lpZ(`6"
        "I5Jevu1mAoGBk(HLse|QTtUw(^H|iM%d&xT_FSCD=HHbw^gk#0jH~?R%V*j1Y$ZD`7O~^P9JW0_hiw<j*sJ`G#~b<cm%~|Or"
        "(fw|-xG}toL_d!d_P8-o`wXDw#4x6)3QI^w>i0Et+=E}chMGE5{*$dR7Y7+8EHvXgq;}jlH{mOipqc_l{WeQCRE2ch;rV#2y"
        "1G>teF*HLYmW^Bs%Jo=xj)`qalUv#xz7YQ6Hru%}JMJl>x~rBXQP}T#TrVaiu=ej=C@#>cZ@(k943u(uSsJTk50jsf~7~PI="
        "26X-!?YCDl<bG{iVi6>39<iy^5ldL%h(k?N^Wp#79_xv!h%#WUEI&eB9jT4Pm|`&)>tQKh{4|E|V3cPc|2#IQ%DPi30QP(1U"
        "#xs>OjlKqvUHX+1*Yz&0_<)JDTA5N$5ViiZ<xtrvb0i>)9A$e7T$d<h4v0Cms(}r_}9aa@8EXq7lSA??t^uaOl`LC5Vd$zHB"
        "=Vq4e-OAFwU6kF`P0_+GaynbZ;6h~;&Tpf<qjg-_<wodNdUDqJGFaow6HUSVw$_({xgPAycVTU|3wOm^FhACemIxy{XV_8dt"
        "wX+gGV?+#gdo^b<o%U6m>*+9XSA)z3{tXviad2mx4(l7hv5v$EJrOe9kj@B&>~aGW^>dQEfdn6bjfnm78lmJ4pYc=m`tkU#4"
        "(*MIhNze(aLz!EH{GmLDz=#LD!Cq*GCUh>)$w1yIddg4&%o|#_eOD{{tzUqQ~^6#E1X@002ovPDHLkV1f"
    ),
    # Fernbegruenungs-Kachel
    "hintergrund_kachel": (
        "iBL{Q4GJ0x0000DNk~Le000BV0000z2nGNE0B<aCh5!H&MM*?KRCt{2ojtEC*;R)7H#l%Y<SPNf8Vg&pg=}392nmUg0Q=hb0"
        "<s7k8G?~u0tSc}X^gpYXxRw_NcNc2A|L@lNZ^P+bkIJ`d*_|^u3cT#Ri~@F_VY+v-CbQ@-81W1b=F<A`*Z>T000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "0000000000000000000000000000000000000000000000000000000000000000000000000000000000002E4Sx3X?>)5f"
        "-m4dnqdnjIoB-|>;t2o%ZUu4@0Kg1VmM%@i3CV{)|Hp?me(}Hm_Bh(}z0c{EAf8|kh)V#dIC4(HdjPO0F3T5x@%)YFd!HZN4"
        "lUul`thH?F_e(zY=50I-4Egkt_^Vs06mVHlkgq@Y))1XCCYmj=2raI|NP5?kG;=lZ&Z!dc=v;^zfMH$@m!+Oc7OI)zkSH>l6"
        "ZnWATHN|=i#UvIVa)0`vJ$oT~M{vNSH^E<{Dby{`0^7?c+E?Fng<!9@p$gm03M+3F+K^m8_JwR(+rwgm{9b5SROMG|vM#x0;"
        "ji-Z<b`xGN-0Z>?$L`8PlR@Ye7A>X85ADu6%u;h(%7TDJGOt)WUFm)?)#723A1R&8yG$g8)#?flrAeYmI`Z@J$k5Kpia;&LC"
        "3>UjX?R&x^GJ3crT?vAQ@sL`aE>mOl)hI6R0<$>&D@AF%OC!Llw)N+(<NOSj>iAeiWLaGvtD!E%GBmWF@TBn{0;t4K+xV%0`"
        "_B?>N<(!1~jt!25-MK_&K11P@G^?rod&g_ruKg@~k=3nt{{9bMKWglKj%%o@s-8g9PUP$K_T%!;<mStINnuW#)11#!9eayJL"
        "_EQ@ATF=V(LE2x<Y+kw?;RH$3%k*qdf)FI(K?mreETLzjn-cCncsN!&^t!%v$}sJ*W2w&nnBg>apWqO?yG6y_C%DeP3Mw?)>"
        "FmRE3Zlly=}Dq+?gYNd#^O>wLZ(5Bt$&Ho)DK$%V?g5`)7olg!hgEj)mPBL7LYft6DzVvLoIP;UZT8$>gAfmD^@DREg*9Kl;"
        "M!N@=eJ%HPlXisqbmR)%#R+UJ^zFYyF>LtH)`BYGb0n^AHS-a7_37Ix*Fv|OCM_Lyw3ku;ky+t4<?&$+_PbJ6o_d^f6Cse0w"
        "Ft93QJ-Q(yJ1(1k73GoEC0C71VJP$`^q@0BJZWA19{Kr51-Gh(!|N6xnueIzJ&++A-e&zA?Ugwtl(@*~9p^Yu})vNARqLKus"
        "Dt)RRdNt8Uif@T1b6o3Uo?xDbCn6WQC!t;<^6fGiWqXlt`>Oa!1z$GRdZfhTtyMavW}#f#x<ov^3I1QlTHh0w^T6}-A*Q!u%"
        "j>y{QF9XByFGBMiAj=dqX|h;N@;0%zBlJs+U`^c(f8lmHs$G$KDPdjdi?u;|L{?kKl;gc9&&kG_Wd7!d$mmG3d^PCLUfU~<v"
        "sy}Du`|5kH2fZsY>OPEVb=Zw}8&Mw;_YmCj-bfkh=}!1$b4~6N-dCRXx>Y8J@_Lh(7Gh$msVCWfGb?mM1npZhLIU^mCf~*@>"
        "r5g8%39)V?1%F3*AI=R-_i#x<_zDn`#qc<(mAu^&;1ETxpozw~>bdo9^>5<OS3%w=ug+P^=aI;Y%+KYz;a&L!G}>7y;vXs^H"
        "gwYMI$&C=tflzI|N*|{k7n7?1=%U!a*k6v{!kEw0+e9P~8imXso_c<s?_2c6H!{ff42l%zl|JwM(7T&s)mDj3D>*VAao+zqy"
        "GvRrX>CFuJuFV?h$MA%9`Y5r^O-97i$Ke0@JhksfkIQr5`FRl2mvOD@xr&i<65hKVaO_9Sk*HVjB)6<SW<{^JpPm3+%3k4Y$"
        "C}zUkJEd9tM5zgG^!j*l<$7;4<Da@`!C;q9D3bGd#?2_ZO3U+YgM@vqDx95%jJ^di{dxzG#P^?WN42rP?vC3E%a*THUAi{=v"
        "BKsKo!7${LXK^QRNzOvVbZP<vl)Lb@k+>1ks+WjmYo!@r3q^_&I~BWlHP#Jw-Yf-?kk~!z;E+J~#37|KR^=_VWFxaXAM(KMg"
        "TGpS|L{f}Di+ZiS&8>#~w;Br^>crnlR;w6vb~TS=`aQWt1eE30E>1+gdTYS|XwS<2HTDrvUSWU6YT*7NPwoI~DA(yRQXTzy8"
        "u#;1Pe({G%I1S)Y(?XRuZ9@Pf4<}+=LSFGA-!K>i`t)Q+Xko)w?SbMJ5dcMymT~5_P<gG|bC`t(4UX;m1+iAiJ-?vv@KP-Oh"
        "&+q5Sq?PyY`1xhhJ6B0Q$Efjy|Ic$x-xHV1!SkPlm|n&$T+daEl#}q@Z8MZ(vr<^eD64!aIgMvu{N;yFfA*IiKTKQiT=lQF@"
        "2pn##QlEU6H~2|$zW@dN{SMux7tXkRkd*okyev5Wc$l=n}M)uukq?(F4r<`SGDQ5SljV(KU<=Jsj681o*qx}yJ{_1fAd?Pe|"
        "Yxg&pbXVz}xdSw2lJX12!ig$onjE*;9Q7Thgnddh3xAhTq>)jci-;?X&XQOK90b<?T?~m+wETvsJ6q5=M)s6aJsgHGMyNT;l"
        "n45Yx-Kh3mPBk#f@L-n%9^c7kkesj7E5dLngUHIeqJioHtU5()Myi8)-#{+ZXd;q<D7OGVn2U2^>QiYfMclO(wCRP~ccbH6@"
        "0gD>-aEE!pGyyUZ<tg4i)8RsSjP}NDJEpLIE!K^Bm-fyG5KP8W;_7WerdhsNxM3hxmZ!PlnBi}~bdDXO+w6ZFk?NB<dS82U9"
        "sY-SlmwX4K#goAQ^ZdVu??;SFJii`ddigco-q&*#qvoU$y?0G;>=`7pyw9U2r>Y9rlb7C`YR{?USxK-}ET@i@`}6bF_Nsd7v"
        "-&zqzOy#Lf+l8=7`?5gdhPP`Z6w&G|J|l$EzC&~p2sx(F2!uMaXD6%#Ol5iKSmB0bnbHr8BA5cRI}lI5L3)6pjG8kK<9lC)%"
        "5Z?34ynYxC~S+(|)VgktO`+Pk->x#+rScqgN5FMDMLg-d2?N=e&xaNAUI|Pez__s{Q1#tIBL9sHN>oqs5cJ|L6U`r|(CL%Mm"
        "@lwcm;9W!H4Ka6MNsYEC*0=)H=ky6zj%v5Rrh%x$@GIZjn0t8McA>iD@%b#8f#sbl$bRXsgvyzKmRK#!b}P-67^PyDq@)GLu"
        "~y*8U+8%ri^nDb-rF0zzbPP~xS!<4EE*IQ|-dr{i<FFyKl_}oV&(xsC(WDAA|*wj4@K0KH`@H_yupY~kG^m{4%9ts7rw)OXX"
        "w!TaG{&#=>;TnG&SJhKbDk*v;1|^A1TwdMv{poooqAHPj^6_nbf(x(c_GX=&V&r(j|L6U`x9>-c%aJ_4wcm;9W!H3j$9KiZI"
        "Z2G@J?E*f`$lr?Vvs0*7~i8bMFz76xzCoDRj>A*s$9N(P8#5WngQ>_D_T_x%9@~l_gi0ikR-LNz1~`!qb8z};|c%shw-h(rE"
        "_G@Z|!$tnm>&1IVXwHy?3qaK5=Bn&c?+fN#z6yQ=^iTZ}+nJUAmrZy)7nNV*EJS>QhPmT#L@j`0YG@J@>oI`%NU%CPaVjLap"
        "vmY3t|ghUbp$vefK^IRV29`<*#&jmdjJyv?R+f2mq@o)<qAkZnDZdhR>heDqn?wA~y%n4A2X2*2^wUwe=!+w!-6{n<ks-}&9"
        "oeL|Fa{}TM(8W(%E1$jG>uV1x0sl}*DY<cfam54miX<fA|<s=uE%mO)TJmLTO{@>I0r$OT~IjZNk^gA(q*)`qX@tusClai6W"
        "cg^cQaa6}H!X+emWyP&mxtpp0o~uyiKHe|x7m)<>I4_Hz7O3{;$-xDjvd!0Xzq^#9R|{RP5~T~(?^DtHzW&s4Q<z!Nb8)>Fz"
        "isEzlekpf)BaPO5}ofik5i4FH1+<;ext7quS71zCjzKuv&%ru;8y@v?H?KndJpPeF!$O|beyF@tqNfq5~QBD(FED#DLFQ2Uh"
        "+MPYNp1jQv1q&svw8ob2F7>a(z{PtLm;NEw9d2$7svueAbcU3IEUc|6aZyH7+ZT>iI4GPE22RO?M0NEk@2s6{C9Z+Sh%j13P"
        "vRE<FilN`P63O9?jlX-tVOhvb>^cB$()l|;2(+eeE1+-J$<Z69;KyOg81&{S2#N~pe#mQRVaYOBc>my~3-+w_K4`>NI%--l$"
        "I$F16KPA1-SQd}a<4BTpxfDi1Z|99fI*0jC?GvD{2dnXjoxork`HEDrQF5s27IiJ-9>0<QPO_Hi4t`%ffQZspE3sKd&)JrZ?"
        "72kZUl9nepADOJ?e9qD13IEUc{~o?iMu|&j1kZ2jcVhaoYr0#A?-MzxWJK?su6W%yf@2rqZ7!9#s%oH1&t;~npoZ4*b*tgqW"
        "qV9@oZdb(T<j^y-u)|Cja>2_N{%kYoUKsHHRZpSxnzCxjy3fgc9lH+^;_|qbpBe~R`-=WkNZtjd2EmG#gEN<Yme`9i~m<0Z|"
        "}(9$>G%}uVPiL9a*vRp+K%C80gK$m*>z%JAb{N`+2is*ko9}Zq>sr{xEKMb=8N9UyoUtttzIOJhFnDEm3*gydTKV!>h6yb3W"
        "tf@r3`E`~RB0uNWaN#VDTN((lCdx@)?<<9qa+)MF&?iECW<jpEovRBbX<D@sp%s>JDeCDEy6F2DBLTWnm`e!LWFuG6b(PKh%"
        "sl}o=zNzujV6-3={;&N5H&82@7OIZHC)~PCmy=5-hlxd3fdHi_%i<nTs+k2i`nyt!}0iz)4RjfStyzRp)SyLmcT{&C`UI|<C"
        "IVC_zQ0+6-*y>-5MOHzpcA-olRT8Nxs&n?4Nv&F*_Y=+iY{V1(ztsQN@ck4=j?3iep5NN<#Ps@Wy1n9?oHWfy-n-^?-_aern"
        "3SVSMQt>vs6t9oF3yvQR71x|!B)?8jGiF1pX!{eHkquL>NCx$cD`IVJGIcgCSFm@i5MhPm+hJhB*&|I*=D14s{2%2oH=<y-l"
        "O8{PMu3uIM;r*B`A>c-i2Ne_5#-{UmmErjql3?d5h2D_mcQHC&w-SIIgOnOOnab?J~h+%hb8;*CZongm}XLm-~Nj-;WxX;s~"
        "C93cnN6+g#J_9p4or<fL<q;JsV8?mHdCv8#|gQX;+T;Fs*)ld4+i`>sTr`_#I<eWY;xoO|oK6tfEH=jP{g$-fpmey>U1Z{qi"
        "(to;{*Es+R&)A*m_$KdDg*C&m5%JWY&alpA2jw+z1Dr3F(Qxsc$4$0B0g;SEO1i4m}mnM`;N7eR}Rp3lk+IFk&eJ%GGPx${b"
        "|L^5{;`07I|I~gbrq^H7-Q)FK#XaVviV?hb3)g+(-W|IcE*gm_mtC^XGi#f1!TEdnI;)ja$M*GoKUsx5cW!IHzurA2y|K-Iw"
        "e|SK4B2MWo8o^Cs&GEdS$|C4pr1k53*rpss+FUveqAGwH5LC_IbJHrYbT$4p6m41TQj-EQ*p2Hg#VYZhwn#@%OiRIT7D;{FX"
        "vvb=PK?sCy7zKxA%45ksJ#Eh6i4It=5bT)(pU^;#KWev*TSOfOEoytSCyDPkkP@iYmE#p9cVZ%r)Zj2%g990LNh~@7;<Qj^N"
        "m({2yH%++~zQ{=xtN002ovPDHLkV1f"
    ),
    # Vordergrund-Kachel (Pflanzen/Felsen)
    "vordergrund_kachel": (
        "iBL{Q4GJ0x0000DNk~Le000C@0001V2nGNE0C`SqEdT%|tVu*cRCt{2olmPZ*;U5xcgQ3vf-x~oASR$~3^6ecX^27#(UvA)="
        "ro}rBQZfol7Vjzv>iBTNE`@~=*R?TW@1DM5i|1(ICm(1ge&{@yI!CB+_iV@I;Z~aI=>%m-gBzz)TvYVWj$-vT6^ugI{*Lx00"
        "00000000000000000000000000000000000000000000000000000000000000000000004k}c=lIczQ5!%I@Y-|000002=L"
        "he001@s!36*S060GQYybcNEAo>cfBXLRw?8vmILqf;aLcy!uNVLT0O0n(X9EBLSP2)(7)5whe5VAo><__y`L&NDwg3PC01JZ"
        "81^@uC0U?xGX2C~~kj8Nz`P47o>$cjl@x4p`E&u=kfHQ&51^@uC5uS}`Whsh~mQh~U&KH7P{w>4HKt1EZyjTDL0Dx)m*#H0l"
        "HUPl|0000uKKN_^000}~C7dx|HAV>TR5|AdUi#pR&(!9;#&>0n$3m22Z1LLx0000+0iO*30AM40&TEKXh^M|U!m8PdyXRR69"
        "V*;<e%<bw3K!uxo(}8)0002*gU<#40I)GGx+;i8V2j{JDQ6kwcrV@bj_X<0!?O^z(oRY|0RR91o`TN?006KNSr>H`T+c#;2<"
        "y=0=B5PKGZ|X`8L#7fd*2%X004lafX@a10I&fFE&u=k!12Ln0{{Tn0B;1QL+7??xu!M@i|tXmsrxel4#Cd8%gZ_uT>t<8fcL"
        ">?0{{Tnh%8GGq8HhT$WUn3Lif4g*5<WprbCyntBt+y4FCWDz)`?w0{{S6nXGHNW)fT&Yl0gkms+A3rJkP6@Jxs|Ak*vE`~Cm"
        "`000~Td^P|8fGg3Z<Fa|IURK$&-ODyZaI?}*@3j89EmN0?Z0$Oj^9ld}0A~fC4FCXOVO(5YVD-I=TPAp(UC>fY72ObA72ZsY"
        "vpKSQzD#H{0gm?wFaQ7mj0ip(006)SAh-Yk0074apA7&2U}dJtGBXkD8MUtHy3ISD*MzuM;+f5J%^UzdP6Zd?1pokmQNU-zX"
        "9EC$m1#Bbs?AmPY`~Q0W+JNMrz1PoGZlVbf33fz{6-h$5Lg5k0000+0iO+@4FCW(pq7!yN*-%jhgxao>(UWD-iO$F#vuDXZ3"
        "I?p66WXAreV*dQ#x4)0000O8GJSX0DzTgiEYn_V?*#<45O>L3Z|D|dNxEw+p`i`DQLF5oM$}l$Up!90KmZDvjG4AYyg4_000"
        "1ReDK)-001^X=eE{5jJv?L1Uf6LtaU=y_fzv*Tc35o%^ZWh?=t`Z0KhfivjG4AY(TB6coE{)pEt`=QH{^V)BTzV$2`_-w3>{"
        "ygnDXd12DgqtV!6ucOC!$0H7ayHUIz^itqp9_wLKs`#R>L!gTHDUA#l&yi>Y1>GEvHR5n68rF*%imvZXxQql4+O~C+`VO0AE"
        "05B5xZ1`*d07EfqkPve~=YB3kswK86xG^%p^$zQq;QBfIdtR5W>Uz8jzh0MTFV?xk0Ow~^`v(9p68LQRYybd<rUV4<e*3Nap"
        "Z@gU@8flhvj+<*v@V9;oXdqy8*_QdX6*CN*P4jAAorAZ>N&DTVE{1AE!#f;fRVsw0|0>4D2{&#2s9Yz9eZE<(jd41w*~eO0A"
        "Nh;*#H1wF(O0iS<-C0{YS4od9P#d-?AjNhF@8Eq?bv0sbo#0T_9a7ecO~kd*}8L*~}5x`~CtP0qh?D!1&;^0RX@vWaZ<vV4#"
        "dIe);7`+so@ue&MA@K|(E?IznlBbW6|Xvp!3fk@Mm6S6!rEw&mZlEJD@|y(YH$oi6Blj@mUxm-xN!JHQ@b{{R5S1)mK709Jt"
        "@;W4#k-?9$my@Kmvr{{Em&B`xZnT&7{ys20w+<HE}Ua}K#t6={C0LBHM4FCXEp*J|tAi+lo68!Tqr(Xk*IPXydg)H;n!mA~l"
        "wQN95wBxwiJk+Uqsyh7IeW^O13!7y`RB*{mz%7FP0{|Ekd^P|8Sd7-(d!JjM&AqP$3;vn%Z?-+g5tq<JZ~@K@_74Ey9N@D70"
        "Kg)&O3O3Hzhp?`wI5gZ>F|J{H9T0@`@Yl!GMk%Pj?YRqKO&var^b}XX4}2VSI_TKVU0PiA+9lZm(oqR6|jE*0ONzthR+57uo"
        "zRTHbmw#0)U@=>1Q4V0lvQ#B*ZZh5P0C>bNctXC$&aj-UO_Ol724BMAQV=yQN<vxZdDv>i4<eX1^`_eE??z`v(9pHu!A#Yyb"
        "d@QL?9zLCwm?!?`d2mcSr_gLth&Gpi9C_<kK_o1WLt5o3@0QWG8*r6{%3&#KtEAimsKPEH$%wMsOza?MQObzk-yy<F4FGvm6"
        "}zSjVIf&Bvj7$1B#d^P}pMIlIdN-GmF^;s3YTKT4ydTKU7#kHI(_O-;f){#9EUKQ)?_pW(Q0gedv4*+0n@Yw(WU~#-jVJumx"
        "&U$Ri0s|d7H(yK3wM2a?$nftj+qb?aS;=N^6D)tyUn}8s0dz6FdoH+BL%**kzS;0h3W5u_2=)&EU~KT&003ZdJV?+isL!v@8"
        "Wz?X4thq`&*MRZ&h6iO9zKE#a2sI%0071YpA7&2R>PYUW+Pkba%yDftgQf1Mg%Q7_P8He`DW{QU#_h-XSFtWHEZ$}=Wdl|y5"
        "MFdowa4{Ho1`i1AzSl02mj1HUI!v4bN<r*IG8-%9{FipPR3*b%h7du<E(ue5GeV`FE@Pkj-t?{n`X96XvY@d5CUpzNv2uVf5"
        "?Cg!Qf>$||tx5XAPa?kB(qVE+IB#si-X0035nAmM#_%QiEy&4kuPGAq^0$~iN^^(=#CFS6`IElc9%rCZ%wfTM!_0{|Egd^P|"
        "8*qoTJ?`7lRz^g-_m8jQNc8H*$7I^r!t>^0dvT@llA-Juw&Dy-wOmJ01Yl7>U1s6*d<~Z-v=Mh|hoLjYj001L_&jtVht5BOy"
        "pRLrO+ch9)tpJe)39XE*ey27x^bG4-_XEKNxE-*60085H&jtVhi&30xU)>?gVrENYddYZeX-nT%%cRyCCTfYg2P%663OcV<8"
        "*QoJw#3%UG-Ez%Zz-h;W_hg+L0p@bi>m0xb@?@Ka^nCF1ojUA;QZjT0RTWZ9vIYCZD<7qI%>heR94l4f!eAMwfXy7-?yGQtt"
        "xDudC&%5J%XHFgJ%`W``UHJF*;XQMK|_sa`ONV0`?C8;QZjT0RTWZQ%hF*@|BsBK9xD06BuNHM(z9b{T}zOM{J)-M{~_OX!r"
        "9#x2xc0#|FKnmsv?^?DOvFE8Hr8LxTMS0JshC*#H2b8-j$($(D+%bw}5%KrMTq;+bV8vTKOULhsUWwX6f3(%}}t{s92o2Ka0"
        "M08l07-RnvXKL1|l$4@!%mkghOpREp23l?JEQC4@*`K{h8EXz#jJk#uao?%eotzCnQ^Qu1>U|_I+006fOJ{v%VSAXZT{AYxl"
        "C7KgvO$nz0f@^|=+8p}q8a#9B4GJSj&|qiJdy3!!i~;r!E&;z0;5^{70aQTj;8xK9!B=dUyE?<%tZA*3J!_6QHS}5|c-X6Hp"
        "^9q=tnRM~Zc7xiV_T)0cQ$vG`KbU;!T!Oe;5P!C1AI2PS-$(dzrFvncfR#79$vrq#*^{p*MIln-?Bf(-q#JV1z85wmz-QWNG"
        "Rv%ar)=%&w2wyu(0(#Rk5udldWw(bzW`$)g!nn>U25>cnbCpGVmJ#ZU=lexJg3XikO9<l~FPPWqkZ|AA1<(btZ!G`MrM!z*="
        "O>TxurLOS_}ITOIznK|*aA&6rbP>j&W1pvPp56OTMcU$YFCd_Ee6wXzM`f&HqB1vn|#KXC9H0l>j$gW>tnzx?RM(|>>BUxtf"
        "ZCU$X5Y*Uep^X&aQ0hWRwVIQs)+{iRgk_m7**gwE;1b`{<*<g5F;EG^{K<NlEt8LePHDTQQw*oAIH!bv1ZgtSrf!A%};J3=l"
        "z1d-QKL4()VdC6z)N*qK7hr#|e}LZz08`+z!SEn<0DY9;APW$(jH+f<YxCnhn>jTnU!DIfbL+?Wxm(+^;AHRn?L>31O9k^<!"
        "3MZxuzwKXHv+&E_-rsVMVOv6*oqR$WN2fq5H%M-7rGF{5YxSXGr*<9GLfwS;ghy3Wlyugo**G}@-<kP%AU5)QQN=w{mz(b6x"
        "JdHx77p;0CKQ@aEIRr05ia6gJCK2O3R2Y<NDr3E<5I74rwBax?P2kPUbKwkwMj^FEeL<Zh%n!^~~l}HdRa2=L7;-`MQr!KA)"
        "3+#vnnvpznPx03(6@g8;t~0JZ?14R#|$%SR@3J;&9K4^e!PeRzJ{-oGDU4g?9~L+K{KWnll{4!;oqHUysyHphi16R|7<P!l{"
        "IA!My%HB+$ny#VN?)ud48*JrCR__6*uUyY#_D7drlCFfZQdaV?_{HADjs3r7gUfBV`1-K0C-))262mo7y&jy==*a6I^IMVLq"
        "XU=#lV_FLsbX(@o*D|D8aFJcR1{&Mnx#Lg-w}>tCTLI>Q{kv`O8v$Tz@Y!HfTEdmhG3`A*8?`b^6}{4!Ywvpk(2G0sI(jpxe"
        "vT}gS_=|1P$<Wi5_m6H-}@dN83Y&La<G5534S90>;XO-Y)X%K^$J|AL02Yvo(YHsU1SAdMAV`8?5YO_y5fVErh934?_ByaVm"
        "VIz+}`))=+G%0;Cirsw*`J90PF!i8*E1JQ~tRbfGN={pHrbLS%6snt^8Y-d)xco+!8<h=lAaa^1VNJG4{TmQSqfPJwRwV{yj"
        "lK79i+(-+jL1CfU<|nBNMp4A{Th0KXAn8SuU5gU<$=Fh|7ZmQ%K}0V;?pbeZ5GdfR}ZUIv1M@nAVQfMvk`oge&0faSpVo)11"
        "7tWHauUOdfz?~SKpVkx&d8G{fu7d#g`1aCcxfes@buglo`x<;e~2r(Z%MwFAg^WU>1Wlw-mhAzX&9Q^qpxB%CK{X0MSjR4Dl"
        "?|nJ=Y_K|r-EE?V*$0ODI(*5<m}9R^3~O`gHJcjQSKr<W5_B&9-uGcNnBNL;J=nkVgWm{n8Tj7IfzJl3^B_1PVj(&YO|UYNv"
        "t!EW6+9I=KSwsajIxLwoy)JMWuz(fTLv#T_a!i=O2}h%hH&^JXo&M_NxB9J5tNWcoezQwungG0bA#UqFduyHWx;2IRmg<QpT"
        "6r;c^4mjLLbMrnrvwkt{B<*UEuUOeC&M>M<z4UU-{-MkN(~J8b>5by|vt2S8VX?s%J_y>sq#Zkf51TJvM@b^1X2^LBf1kPVS"
        "ie)4zV_zKp%E1KME!&JBJeDA?us;Cn9%J{v4TtI<^mpNmem&4s88-}fY&kO-hI**290$jT@YyX(MEuLD8C*dVya1ZR8<uz%+"
        "QzY$tsm*<1;y)5`_a1|j~zLtEgG_qAf8Rd~t@>rYynF&;{&`pURVs|-HC4N3Ha_{RMfd~eoVW2wkUT*FyJm|4eJ{|!^IQj89"
        "f(ZYN1{gXwp8(-95ZvQYobbQ?`)}O;@t?oO-{fFm|IP`1BTRu^?g!s{J@DD!DiAve<``<8X17siy)`^*>KRp^v#(CRW=i9=1"
        "|nG|l_23dVt#88-My~`-X|RKFMaKE_iz2l=lQ!F0PNqn!Eb~qu*?16d#?vR8(hqb?&9x!>rn%&Y@TPfUcDac`~5sBLN1iq_h"
        "n+%nn#)m-ro0jG@_g@O8PL;^XUx^B9mGR5VF#9U$sFqtbPv7(rWX<^6%dFXk?zToZR6EXZ-WO|0@p;`QF!a%V7V`4}K%`fL-"
        "nf-+Mjq+2CSo0@iAf)wBFsYe_a0#(13xt2W@unt5eH82fHj>~v|c*2q3fso&-39Q$zoYukE)1Rok4=n4?MnOV)i?tQOD2f;l"
        "anz7vbT5b{S-)({42tC}AUB>r5F8FM4F*U)eWd{7|y?<uT8uoL#l)K;|c2Aj8s+Sqtc#7>$v-Ne91n%<-kBdA0K6F05Z_|ut"
        "l!oill^Ps)8Ty<u_Q<5}eXmC68OzBXj$3lZj|lefw!m+M9&W`h<9i<)d^VU(OORCPdggbA=*?NjzDM-DY_cYHKF>6|qTia>V"
        "W{_mAmMgEaF2(Ub^AV6R#+eG-)(^32y?g<yNvIBZ1CA&Hi+H%$mTS*<~Mrz-_){W`g-4AdMu^_ge+L71ql%t=)Vyh#IZhizZ"
        "EEWxjI3@^&q&%qd4QGF`zr+vAV*3S9X4|f42jEBh2Ae>@vRhvB779*<?c05~eBPt2OAlrhIZv$)pRTzu)_QZ-vf%%#3r^7%G"
        "mZX;eQo$A4<uRP#d3nw9{-&zH^DZ=E|^0(0+sH#!LJ@u+1i!%1fe%4Na+-6r^rFo#>R%lO{M1)mLOap{x$xfz0N^fdU=jDR="
        "Z(z&DAQgMjgV`@*ReZ+BD$zS&Q?0aers#*=JMx)l4uoVdO1PESMo&_3_5!LK!Y^!~T2Ok6p*VEGk>?c3|_I->vzP#S{N^gfL"
        "XPo6HmjU~CyWls%TyEJe<9i<md^VWHHRX+2mvL{(l`YRUb<Ri2yj2=-Wu=lTdbQW1i(O^}Yvp^Hq09{JE1&(?qfsjntUdY8u"
        "B&!UXL=f*m6o^4y<5RTdGBTAnmzRZK?4b$qaUAbWl||OUycylmtXt%lY6NG+ZuFPUzTvXKm6$rJ#ofsbK+q>*uUEazY*p#x?"
        "RTiJ_q=0(9M+4^^`XDe5N;3pyJe8?_SF#r!o>}%L-tqkHee*!H@Ad^*Yx+J4Umn8c291RnJvM79`NPa5;)#7O{=eP0c#=2yG"
        "c3c<F=u9TsGCXM7Z}f42#KBV5Ahb{XIM9N@D-H%p6LYc6W7BvQpNnq}3Namz|2d&MrBo4WV?pNks0+FZwM)YfR%vc8Xg;^!Z"
        "RmiejC)??rL;wK)))V#~NWAFPr7lH&paF0jL87~b2v&MmN8Q8zu1iuk3VPw0E?|mNd*`OQ5?$}(?{AsSic0*l^b9T<!{K?u}"
        "%i1+$=kd<nd*AmSrb@@B=H5rycZ}Nc+Gx<r(0y6U+Gqs{1Pa$t6I>P5n%I`ll~DvY#CPxCa|Vht{-v*d?!g%^j(2$<*~;RKm"
        "wkI*<LF@jZWsJUxP+1HGQRhD!DoXmT7oqtbV~@HmrB;kB~|EpOC__Bbu{1mZ!m=$>ef@^n(>=5+-ju5P?vwp)9P0FpI(m}+U"
        ")!NDY=&y?tQQ4a>+dWEI<gyy>@Ik^w}{zL4pP#IwzlO>N2zhw<fl6e2fs?@^54`YGd!;I|7=qETcHzWrQPs<c#GgVE=9t{Kn"
        "(^jYnl9yNvIBUhvuA5mTa66RMtOSuSk7!WsL#)44b83L%`E1<0}jE_S141$vC+l!5k6+HR=Tpl0W7b>f~HnbH5@U>&#T1O&b"
        "^gEk|K^77V75D^H}0*Ia<Ap#6t0yFjzBwWWcTTX7OTr&hWM7E6b*_t?KWAER5baak;ZR~xGBZK`rKlqL3@*9u9=yn<3`yAl2"
        "-7w#k<<aH}Tur2Ef;T67kY)(pd*kV7h+V5Bvi81JI(e3iKvw>j8PL|#@Y)mR+SBRUlj&YV-Fmw2&908doTV+Zr7JxXn$6XZ*"
        "Wu`U7IjXkxt5%JCY2!JdgcmllxTWZA`{#=R`*fjIZZg@QQGZe@9P^G?BDsoZ@fLfaSzUBm+`&F1fT5&X^GVmqBoTp$VMh&sl"
        "ZhPFY8X8%@OrEr@dl#mTUlqdRqt*Kv5yQOG-DR98=$`$cC6kroy-DJXkFe9hL9D_l^59{^IMuz1r_Mn=^hSuz%+Pzwvhc#yv"
        "QjUB>qw6MVM$Y~i=93SxJ=VmGz?SFPO7jiztU46h%n2D)ab-H7*I*HMjiD;StFvY;U=N7qJ$b4$%@K|-9DIr-Ov;Lc-du`P~"
        "wwk^uKM|8fA4EFCl;5Xi`-?%onV3+Z|#{{2kK0`hvnN#+-wcvG$TIYC}bNc+>5Vh85iJcy^_uualde&*5W2kEeb?P{8G!;+4"
        "^_bez?p{M3|L%RygPx3OZ!pk0j|K@5AVibHEJ#qtpCDmAa~f^w{&+oAx~UDnLQGv)b;NPH-vxK%(#;~WfB1X9{xGgRS6Mo8$"
        "{D}*JK%k=f9C+d@%H@2tvRDz#`iuB_-xy=q~Eq0O9<7a8H4XW?<SrKn=jKgL%@3Wy=cz$-WyLut0s0jvaG<~f6Gg7!#t<7Zp"
        "tY4oKK%x$IzxzzR!=DbMDgJ`)GzbbM9+p<XK6177Wya1PuTpSkNYiwV)u5%eMcN#)T<U9m!i=%VV^blhZk=S;it0-w^2Np6+"
        "vD^*l%Jpk6W$@j3+d%U}5A`&WMTm+pV-H$Sz=Ly~Oi$Wff}|N6mq?#uYQKYjM(I%8jqeXj8T!Tya2e&hN4#-rPf(e1K>?|m%"
        "r+16!kzikz+eVTu5`DFRL3P*_CB~SN5cv^y&eI|RdKPM}o`}h8PUP`vcdd*1JjNw;g*|C~Y&x~@*5bM905pNmlvTyJEIz?+9"
        "{!|uKGo$L{w}OYMAVHn~;_#PI3lQFxWiWM4{;g(Gm7ZnWro{G{Ehm?WYi(qih!EQ7pdRm4a8;yLcz3;-M#(&=*p~N^jac#_N"
        "#=AP-5J*)rUW|Q{N`65U1!;*`?FwZOR#@qg5P*9zi|}1F{)i|f$x0`@Y&X73%_k~mMD3=MkFH}pki~W$i;g<PpboY?J0jt=z"
        "N~3X9xEFn=Xw%p>B<AUH00O?yPh#GxSqNTAy~0Xqamm)1Dw9YhLJqf*#{pQg!O%GhQ;@6C~&;+e&Z{WAFRB7nyiIOO|W%{aJ"
        "Rw1vi_Y>O!1}?9}jM_4{_Yi4}NAQYQkKRuH4d9N{4e_HQik8_(xAj$$`Pwab@)@4YSfZ0o{962$HhVz)FH>UAMVI4211dPI{"
        "iA4`gDak@)c_Z(-uIPhg$``t@Wf|&pOkAHhHeBTfL;cpIco!Gzez;8US-*|MpF}huz1HSjR;IpmE7Jl1eTvP72M44o5?Rgie"
        "mZ(jYKgPLg<&CX*qvd@z=k&#St=qYGKHvNATPXAY%6R9izwu~XGas-R#5hl!-%Iu~L+Yh`HA9~r)0#8s$1ZyZx1kjPsDs}dB"
        "<TG37+H{@0YJRg`Sh_*o&Q#VpxdL={H#Gji&_b0Hdj=S31Q1V>+@SxT)okk3$d1Gx`=usFc(~%`?}i=HB@MexN6g{GJfr)pL"
        "-D8YrjXAl=SVHlO7q)GOqpZB{+Jp6JY<w0l)G5e&f;Y#t3#9-+L_Z+16((zilz}iTpKB^LviTnrgM?bgH0b$7O<76EuI?pFP"
        "p9iQt>k!CdFP)`ni^-hba>jNL%Hv2Lwr9_J~>uNY(9@5Vojb<0p^O`zOJ`?+eyyj({d7uV&#y=Ro~+vSgAWb@{;x%0J*YL<1"
        "?^Jqr3CrI$%AOe8wbuCDUriEt<5-z1Rzg05{wRx_Q6{t1*((Hx4_AcsK=EKiX%Vg|&0|ggXeP0@YE&Y%r9Pjepx9RcGQ1B?_"
        "-leBN338&3KnZTjDBH@v|NB4xeTeJC{*42E<GKCDy8-OR(d{z6_c*?H3w*X^*~)KQ4DSLyN9Z0z;Q7;U{cI*`wI}8^5z0iy%"
        "ONx2>g_0=iDXt<nU!!(E;0A~_q}?M_3oo%c06?s16woVHDi{IDP!%;pY+Lhc5DcOJ|&N#Pta@EtiQ`YKQ;FLJ7s}^mVft_oY"
        "#VlIIm|{HCvhm2^uVDc6F-U{Hy`Owe)mF_cBfw+)OA{ShFSKBD>JjJj|Dt)AR0q|CA!CD!Ao+bVx5^TgJ7eo0@?vS<B*Nhf|"
        ")Fb=Ov1*b;5N7{QG<TZ~Nc5mu_W!~P8ge&ad)#*ysC2zD9Ydko)u3VgO@*}`vI1Q#A(E^VsZaq7u<tE8|;>|RZ}fU79=bP?|"
        "@x2%<DW}`RD@j_VN`PQy~?0EXD#xyg+t*5=2fzHYZ_a1Yv=|~3K9qw3Zp_Mt!=HX{U0|E~gBAco!F_clurfQJjfrgK>&&i)l"
        "kH}_ao3+x-XVwWl6I2z>$V#Z7_GBk~?(E+8F;KA$p^dR*MnW@`AO7@*9!6v?kJdQQgPO?vdb7pYr>j-emi*iT?B5vRH=fgP9"
        "MNtZ-7e#MkKuc_z-L>Yt^BsD2w}?%vyM!>;&|WRlL4sB{mjHp1ur|!OC<fXJ;IfhTlVaq$^z)Mm;HPGtufSN7;1uq^V5@o2w"
        "}^FI0U!0>|2&`i0zS;&|{~TrE@XYd9i!n%R3&Dq{OnFF`}nH33&8<Ij)q<$LqaUtHAypAN<Di`i&#njicLTeD5)Q?-uxM%fm"
        "ww#O_cJN$#ZVuT{QRGv1dP#a4OUrABzk^Bv7lYmm@WTJCf0y-Z!_@vAfMbLX{Dp}yAu!H@A0b1g%UprE$8LtM{Z_jykc+-0e"
        "WZIo>;S+W_W+FI5fbKJ}JaL&s%9+J!l`*(cs8_(-Ej%qiKZkO@BkMDc8z-L>YE&aBOaRI7{T_#pFp_^MG>B3SIyV`uvZ20Hr"
        "h}@LWJ-U|Xzu(JFpZvb(`}h8PyP=*tXK?AK%v0yD?OW>!`rd{*0)uQdhb$|a&8_!2{o&;MoP1x(QUeN~tM5UApHl;iw{5vhZ"
        "(OJi7|XwV+~>W>8h_m-&A(LWTtsWj$%PQA@M>A63U1Z}EbF%Z%sQ|89NF@Ex0@+!nUN@tc5%8RV;PQld0qaE`SI$YFZJDX(B"
        "LK-Eo!i%+e@&cCG~q;?;ZAU81Ng<>o<;QH|_?o%lO{M_PuN1v#rPBD@kf%H0MeAgQ3@B6H)YY_<4K8Dr<n%60Y*^HDZ@tcU7"
        "p9`<NZ`<^h&;(~`eSp77STYvZRijQgd-&oSq`Td(u(Sy5k!q1J@3cDx1>9wcM|MiwA=P~l5ss<ZFS3_VjDL4pPyqh?Ysr6#z"
        "#&qYw1dAZ>FvDwmZt&Bn@y51o@n+qGFdz6mpS@W;8#WtMoXc!pIczLZ3`qJOqLj*87BDjfQCq@K3dj~n#zcIjXJg?t4qTO(g"
        "YM1f7kL!E4z-L>JJ^Z#=yqc}k-dSF_#1r=Hczs`6O0D<vS&3y$XgwpM<(RM9a&KvtBFTDW0=d`UI_5-r>E0ZpS2M(KNvCXm@"
        "9U>uYHYJk-PaiJx!=2m!Jcyb-?e2cdyn<<^Qq5i3Au06Y-qO9gJw^&<ubM8T+iX<>}%iaJ;_QnbzhbdXk{fldyy^s=AF(pE8"
        ")XMRhOjm{c#OPphs-WziWKA&T&^~e2wp#A~L$sMA3tt2yV*1actRF-hcEnzwqdqw`|0S{Ts*r;WwVoZyeQbv^a`g#`iw9?>z"
        "-R+j{Kjw{_7gL`#TW?TP-2^2<h+;7yq`I_HUgZO&@;xvW$(>vo=P&%V2MJ$wDFb=`F@`OA!KW)SBZNL_YpDdW1-xq8l__hF5"
        "{Nw34->)5yUdjODSR@I^R;2_SSj=wthdX5MHJiA&860)(z{XPPkdC2C6#{5+;$<z|etaMY$DOFfCL*eheG&9bTiLPfR;yZS`"
        "kw!~w*Ph=RS<5{uM}lkx3JrLo-+*R?<8|viYg{Y#Z%q4#-*`U1aU{FZ%TeqyzW4Eb?>XSJt;e2zTNjAk`NXaUhWdDhnjm4!A"
        "mJJi+;!j~$@`2H>|p=Kw14=G=kps!vKze|#V+G}AJ6xm13ue&4DpcU8WHpPlfKW(3-z@&)6&mn0_6L%Ynr;|mXN)flxX&jY!"
        "0lKQEDmWZh!2%yE|{X^w#sae`-vZ7;fY)Id<;$x!0#dOCSB%wf+`!1B7h;yq9`w5a14at?{6LuJ&CXWO(qPjSIDmT))SI1TQ"
        ")F^7D5GoUh-D&tr}4{@TkdU2wCqOdr0_JF3?NR*&;;>_-w?ZT_`~*p?FRSbB1e^Iw9N#z*7DScyXW3dHcwxArXo_HSJKhu?T"
        "!zwzjHV-82M%lO{M@x3nvpKV$8_S?EpanYyc*%NscjGm|GbHrilse4?Hi=SRwOZ?(9bD#9rj;q}deV;i6yZxaBHB_%8a~FF?"
        "c6^*??zxsQyh|DGJsyx`bKtY=Xg2RXvXkmydxkSRW-3_l_qAg+v+4~EJu_OHm#^36L$6`2zr~(pb6hn`@l2MK^Es#?cr{UNj"
        "S$alDLTz+=sy3RBM7bvY)x#7(CR4LmcEY2R35<@&+tZz5d>ucjUKz!^<e+Twtx7Ix8XM)&2G%)Xm%Ojdw<{iTJYJf=O}(#7b"
        "<j9Px*D*l-OmZiZx-YJyEY^6l&iyr))AiPkbgjckOqz1Uox+mp^iYmT}d6zCYX7I=;uy`?)g_X<cjUTs_wo+qbyy?)1AO?WN"
        "u|r@q(O_H1P>$k1)I^JM{r2MF%q`)_T1w;vOqk0y*;{C&12$|vuh3vR7rx|dF7nTOu-vUEYu1lP+o{quX@GbIz;l6}a=8sC3"
        "3XS_uOGo{(04&T1!HDLe7wtx7Ix92w=!EVgu$aWdudmrC>De&2@XK%j^po`uo%B^FveZBJ<rwnKIw7I<g$~RwmbdDv;7Pq?R"
        "S&&e3%rzV8j&_!n^z-<!Suo(An>t7Ai{GKneH^P9*eolo`}Mc!-2V8EcV)GTt^P&;XT<}Z2zIs#a<G5cKNyd_?Z(-__uk(32"
        "I%4c0J70p!io8WR{#J207*qoM6N<$f&"
    ),
}
# === ASSET_PNG ENDE ===

# ---------------------------------------------------------
# Single-Instance-Schutz
# ---------------------------------------------------------
class _NoLock:
    """Platzhalter, wenn die Sperrdatei nicht nutzbar ist (Programm läuft trotzdem)."""


_NO_LOCK = _NoLock()


def _lock_file_path():
    """Sperrdatei plattformgerecht ablegen (Windows: %LOCALAPPDATA%)."""
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(base, "ark-ccm", "ccm.lock")
    return os.path.join(os.path.expanduser("~"), ".local", "state", "ark-ccm", "ccm.lock")


def _acquire_single_instance_lock():
    lock_file = _lock_file_path()
    fh = None
    try:
        os.makedirs(os.path.dirname(lock_file), exist_ok=True)
        # Kein "w" (Truncate scheitert unter Windows an der Byte-0-Sperre der
        # ersten Instanz) und kein "a+" (Append ignoriert seek(0)).
        fd = os.open(lock_file, os.O_CREAT | os.O_RDWR, 0o644)
        fh = os.fdopen(fd, "r+")
        fh.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as e:
        if fh is not None:
            try:
                fh.close()
            except OSError:
                pass
            return None                 # Sperre belegt -> zweite Instanz
        # Sperrverzeichnis nicht beschreibbar: ohne Schutz weiterlaufen,
        # statt den Start zu verweigern.
        print(f"Warnung: Sperrdatei nicht nutzbar ({e}) - kein Single-Instance-Schutz.", file=sys.stderr)
        return _NO_LOCK

    try:                                # PID nur notieren, Sperre bleibt bestehen
        fh.seek(0)
        fh.write(f"{os.getpid()}\n")
        fh.truncate()
        fh.flush()
    except OSError:
        pass
    return fh


def _show_already_running_error():
    try:
        tmp = tk.Tk()
        tmp.withdraw()
        messagebox.showerror(
            "ARK CCM",
            "ARK CCM läuft bereits.\nEs kann nur eine Instanz gleichzeitig geöffnet werden."
        )
        tmp.destroy()
    except tk.TclError:
        print("ARK CCM läuft bereits - zweite Instanz wird nicht gestartet.", file=sys.stderr)


_ccm_lock = _acquire_single_instance_lock()
if _ccm_lock is None:
    _show_already_running_error()
    sys.exit(1)

# ---------------------------------------------------------
# Konfiguration laden
# ---------------------------------------------------------
# Basisverzeichnis = Verzeichnis des Skripts (nicht das aktuelle Arbeitsverzeichnis).
# Doppelklick/Shortcut kann unter Windows cwd=C:\Windows\System32 setzen.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# interpolation=None: '%' muss literal bleiben, sonst wirft '%LOCALAPPDATA%'
# eine InterpolationSyntaxError und der Pfad faellt still auf den Default zurueck.
# inline_comment_prefixes: erlaubt "method = steam   ; Kommentar"
config = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=(";", "#"))
config_file = os.path.join(BASE_DIR, 'ccm.ini')
if not config.read(config_file, encoding='utf-8'):
    print(f"Warnung: Konfigurationsdatei '{config_file}' nicht gefunden oder leer.", file=sys.stderr)

IS_WINDOWS = (os.name == "nt")

if IS_WINDOWS:
    DEFAULT_SHOOTER_GAME = os.path.join(
        os.environ.get("LOCALAPPDATA", os.path.join(os.path.expanduser("~"), "AppData", "Local")),
        "ShooterGame"
    )
else:
    DEFAULT_SHOOTER_GAME = os.path.join(
        os.path.expanduser("~/.steam/steam/steamapps/common"),
        "ARK Survival Ascended", "ShooterGame"
    )

DEFAULT_INITIAL_SAVE = "Initial"
DEFAULT_LAUNCH_METHOD = "steam"


def _cfg_str(section, key, default=""):
    """Liest einen String aus der INI, ~ und Umgebungsvariablen werden aufgeloest.

    Wichtig fuer den plattformuebergreifenden Betrieb: %LOCALAPPDATA% (Windows)
    und $HOME / ~ (Linux) funktionieren damit in beiden Betriebssystemen.
    """
    try:
        val = config.get(section, key, fallback=default).strip()
    except Exception:
        return default
    return val


# %VAR% (Windows-Schreibweise), ${VAR} und $VAR (Unix) - bewusst plattform-
# unabhaengig, weil os.path.expandvars '%VAR%' nur unter Windows kennt.
_VAR_RE = re.compile(r'%([A-Za-z_][A-Za-z0-9_]*)%'      # %LOCALAPPDATA%
                     r'|\$\{([A-Za-z_][A-Za-z0-9_]*)\}'   # ${HOME}
                     r'|\$([A-Za-z_][A-Za-z0-9_]*)')     # $HOME


def _expand_path(val):
    """Loest ~, $VAR, ${VAR} und %VAR% auf (unbekannte Variablen bleiben stehen)."""
    def repl(mo):
        name = mo.group(1) or mo.group(2) or mo.group(3)
        return os.environ.get(name, mo.group(0))
    return os.path.expanduser(_VAR_RE.sub(repl, val))


def _cfg_path(section, *keys):
    """Erster gesetzter Schluessel gewinnt; Pfad wird expandiert."""
    for key in keys:
        val = _cfg_str(section, key)
        if val:
            return _expand_path(val)
    return None


# --- ShooterGame: plattformspezifischer Schluessel, ShooterGame als Legacy-Alias ---
_PREF_KEYS = ("ShooterGame_Win", "ShooterGame") if IS_WINDOWS else ("ShooterGame_Linux", "ShooterGame")
_ALT_KEYS = ("ShooterGame_Linux", "ShooterGame") if IS_WINDOWS else ("ShooterGame_Win", "ShooterGame")

SHOOTER_GAME = _cfg_path('SETUP', *_PREF_KEYS) or DEFAULT_SHOOTER_GAME

if not os.path.isdir(os.path.join(SHOOTER_GAME, 'Saved')):
    # Fallback: z.B. Wine/Proton-Setup, in dem der "andere" Pfad gueltig ist
    _other = _cfg_path('SETUP', *_ALT_KEYS)
    if _other and os.path.isdir(os.path.join(_other, 'Saved')):
        SHOOTER_GAME = _other
    else:
        print(f"Warnung: '{os.path.join(SHOOTER_GAME, 'Saved')}' nicht gefunden.", file=sys.stderr)

INITIAL_SAVE = _cfg_str('SAVES', 'initial', DEFAULT_INITIAL_SAVE) or DEFAULT_INITIAL_SAVE
if INITIAL_SAVE.lower().endswith('.zip'):
    INITIAL_SAVE = INITIAL_SAVE[:-4]        # verhindert "initial.zip.zip"

LAUNCH_METHOD = _cfg_str('LAUNCH', 'method', DEFAULT_LAUNCH_METHOD) or DEFAULT_LAUNCH_METHOD
WINE_PREFIX = _cfg_path('LAUNCH', 'wine_prefix') or "~/.wine"
WINE_PREFIX = os.path.expanduser(WINE_PREFIX)

ARK_FILES = ['Config', 'DinoExports', 'LocalProfiles', 'SavedArksLocal', 'SaveGames']

_saves_cfg = _cfg_path('SAVES', 'dir') or 'saves'
SAVES_DIR = _saves_cfg if os.path.isabs(_saves_cfg) else os.path.join(BASE_DIR, _saves_cfg)
BACKUP_INFO_CACHE = os.path.join(os.path.dirname(_lock_file_path()), "backup-info-cache")

# AutoSave-Watcher: erkennt ARK-Start/-Ende per psutil-Polling. Ein Prozess-
# Handle gibt es beim Steam-URI-Start nicht, deshalb kein subprocess.wait().
_ark_was_running = False
_autosave_offered = False


# ---------------------------------------------------------
# Hilfsfunktion: automatisches Nummerieren
# ---------------------------------------------------------
def auto_number_name(base_name):
    """Erzeugt automatisch den nächsten freien Namen."""
    counter = 1
    while True:
        candidate = base_name if counter == 1 else f"{base_name} ({counter})"
        if not os.path.exists(os.path.join(SAVES_DIR, f"{candidate}.zip")):
            return candidate
        counter += 1


# ---------------------------------------------------------
# Backup erstellen
# ---------------------------------------------------------
def create_backup(name, validate=True):
    if not name or (validate and len(name.strip()) < 10):
        messagebox.showerror("Ungültiger Name", "Der Name der Sicherung muss mindestens 10 Zeichen lang sein.")
        return

    os.makedirs(SAVES_DIR, exist_ok=True)

    # Automatische Nummerierung, falls Name existiert
    name = auto_number_name(name.strip())

    # Unter Windows kann eine laufende ARK-Instanz Dateien sperren -> Abbruch
    if ark_is_running():
        messagebox.showerror("Fehler", "ARK Client läuft. Bitte beenden Sie ARK, bevor Sie sichern.")
        return

    backup_path = os.path.join(SAVES_DIR, f"{name}.zip")
    saved_path = os.path.join(SHOOTER_GAME, 'Saved')

    if not os.path.isdir(saved_path):
        messagebox.showerror("Fehler", f"Verzeichnis nicht gefunden:\n{saved_path}")
        return

    try:
        with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for folder in ARK_FILES:
                full_path = os.path.join(saved_path, folder)
                if os.path.exists(full_path):
                    for root_dir, _, files in os.walk(full_path):
                        for file in files:
                            abs_path = os.path.join(root_dir, file)
                            rel_path = os.path.relpath(abs_path, saved_path)
                            # ZIP-Spezifikation verlangt '/', os.path.relpath liefert
                            # unter Windows '\' -> sonst unter Linux nicht entpackbar
                            arcname = rel_path.replace(os.sep, '/')
                            zipf.write(abs_path, arcname=arcname)
    except (OSError, zipfile.BadZipFile) as e:
        try:
            os.remove(backup_path)
        except OSError:
            pass
        messagebox.showerror("Sicherung fehlgeschlagen", f"Fehler:\n{e}")
        return

    update_backup_list()
    show_info("Sicherung", f"Sicherung '{name}' wurde erfolgreich erstellt.")

# ---------------------------------------------------------
# Sicherung duplizieren
# ---------------------------------------------------------
def duplicate_backup():
    selected = backup_var.get()
    if not selected:
        messagebox.showerror("Fehler", "Bitte eine Sicherung auswählen.")
        return

    src = os.path.join(SAVES_DIR, f"{selected}.zip")

    if not os.path.exists(src):
        messagebox.showerror("Fehler", "Sicherung nicht gefunden.")
        return

    # Neuen Namen erzeugen
    new_name = auto_number_name(f"{selected} (Copy)")
    dst = os.path.join(SAVES_DIR, f"{new_name}.zip")

    shutil.copy(src, dst)
    update_backup_list()
    show_info("Dupliziert", f"Sicherung wurde dupliziert als:\n{new_name}")


# ---------------------------------------------------------
# Backup wiederherstellen (sicher über Temp-Verzeichnis)
# ---------------------------------------------------------
def restore_backup(name):
    if not name:
        messagebox.showerror("Fehler", "Bitte eine Sicherung auswählen.")
        return

    backup_path = os.path.join(SAVES_DIR, f"{name}.zip")
    if not os.path.exists(backup_path):
        messagebox.showerror("Fehler", "Sicherung nicht gefunden.")
        return

    # Prüfen ob ARK läuft
    if ark_is_running():
        messagebox.showerror("Fehler", "ARK Client läuft. Bitte beenden.")
        return

    saved_path = os.path.join(SHOOTER_GAME, 'Saved')

    import tempfile
    tmp_dir = tempfile.mkdtemp(prefix="ccm_restore_")
    try:
        with zipfile.ZipFile(backup_path, 'r') as zipf:
            # Nicht extractall(): Sicherungen, die unter Windows erstellt wurden,
            # enthalten '\' als Trenner und wuerden unter Linux als eine flache
            # Datei entpackt. Beim Entpacken vereinheitlichen (+ Traversal-Schutz).
            base_tmp = os.path.abspath(tmp_dir)
            for member in zipf.infolist():
                if member.is_dir():
                    continue
                parts = [p for p in member.filename.replace('\\', '/').split('/')
                         if p not in ('', '.', '..')]
                if not parts:
                    continue
                target = os.path.join(base_tmp, *parts)
                if not os.path.abspath(target).startswith(base_tmp + os.sep):
                    continue
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with zipf.open(member) as src, open(target, 'wb') as dst:
                    shutil.copyfileobj(src, dst)
        os.makedirs(saved_path, exist_ok=True)
        for folder in ARK_FILES:
            full_path = os.path.join(saved_path, folder)
            if os.path.exists(full_path):
                shutil.rmtree(full_path, ignore_errors=True)
        for item in os.listdir(tmp_dir):
            src_item = os.path.join(tmp_dir, item)
            dst_item = os.path.join(saved_path, item)
            if os.path.isdir(src_item):
                if os.path.exists(dst_item):
                    shutil.rmtree(dst_item, ignore_errors=True)
                shutil.move(src_item, dst_item)
            else:
                shutil.move(src_item, dst_item)
        show_info("Wiederherstellung", f"Sicherung '{name}' wurde wiederhergestellt.")
    except Exception as e:
        messagebox.showerror("Wiederherstellung fehlgeschlagen", f"Fehler:\n{e}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ---------------------------------------------------------
# Initiale Sicherung
# ---------------------------------------------------------
def create_initial_backup():
    if os.path.isdir(SAVES_DIR) and not os.listdir(SAVES_DIR):
        if ark_is_running():
            # Beim Start nicht mit Fehlerdialog belästigen - später sichern
            print("Hinweis: ARK läuft, Erst-Sicherung wird übersprungen.", file=sys.stderr)
            return
        # validate=False: der Name kommt aus ccm.ini, nicht aus dem Eingabefeld
        create_backup(INITIAL_SAVE, validate=False)


# ---------------------------------------------------------
# ARK starten
# ---------------------------------------------------------
def _launch_via_steam_uri():
    try:
        if not IS_WINDOWS:
            subprocess.Popen(["xdg-open", "steam://rungameid/2399830"], start_new_session=True)
        else:
            os.startfile("steam://rungameid/2399830")
        return True
    except Exception as e:
        messagebox.showerror("Fehler", f"Steam-Start fehlgeschlagen:\n{e}")
        return False


def _ark_client_exe():
    """ArkAscended.exe suchen: erst im konfigurierten ShooterGame, dann Wine-Prefix."""
    direct = os.path.join(SHOOTER_GAME, "Binaries", "Win64", "ArkAscended.exe")
    if os.path.isfile(direct):
        return direct
    for base in ("Program Files", "Program Files (x86)"):
        candidate = os.path.join(WINE_PREFIX, "drive_c", base, "Steam", "steamapps",
                                 "common", "ARK", "ShooterGame", "Binaries", "Win64",
                                 "ArkAscended.exe")
        if os.path.isfile(candidate):
            return candidate
    return None


def _find_proton():
    """Neueste gefundene Proton-Version liefern."""
    steam_roots = [os.path.expanduser("~/.steam/steam"),
                   os.path.expanduser("~/.local/share/Steam")]
    proton_dirs = []
    for root_dir in steam_roots:
        proton_dirs.append(os.path.join(root_dir, "compatibilitytools.d", "proton_"))
        proton_dirs.append(os.path.join(root_dir, "steamapps", "common", "Proton"))
    for proton_dir in proton_dirs:
        if not os.path.isdir(proton_dir):
            continue
        try:
            for subdir in sorted(os.listdir(proton_dir), reverse=True):
                candidate = os.path.join(proton_dir, subdir, "proton")
                if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                    return candidate
        except OSError:
            continue
    return None


def _launch_via_proton():
    if IS_WINDOWS:
        messagebox.showerror("Fehler", "Die Launch-Methode 'proton' wird nur unter Linux unterstützt.")
        return False
    proton_exe = _find_proton()
    if not proton_exe:
        messagebox.showerror("Fehler", "Proton nicht gefunden.\nBitte Steam Play aktivieren.")
        return False
    exe = _ark_client_exe()
    if not exe:
        messagebox.showerror("Fehler", f"ArkAscended.exe nicht gefunden.\nBitte 'ShooterGame_Linux' in ccm.ini prüfen:\n{SHOOTER_GAME}")
        return False

    steam_root = os.path.expanduser("~/.steam/steam")
    if not os.path.isdir(steam_root):
        steam_root = os.path.expanduser("~/.local/share/Steam")
    env = os.environ.copy()
    env["STEAM_COMPAT_CLIENT_INSTALL_PATH"] = steam_root
    env["STEAM_COMPAT_DATA_PATH"] = os.path.join(steam_root, "steamapps", "compatdata", "2399830")
    env["STEAM_COMPAT_APP_ID"] = "2399830"
    try:
        subprocess.Popen([proton_exe, "run", exe], env=env, start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as e:
        messagebox.showerror("Fehler", f"Proton-Start fehlgeschlagen:\n{e}")
        return False


def _launch_via_wine():
    if IS_WINDOWS:
        messagebox.showerror("Fehler", "Die Launch-Methode 'wine' wird nur unter Linux unterstützt.")
        return False
    wine_cmd = shutil.which("wine") or shutil.which("wine64")
    if not wine_cmd:
        messagebox.showerror("Fehler", "Wine ist nicht installiert.\nBitte Wine installieren.")
        return False
    exe = _ark_client_exe()
    if not exe:
        messagebox.showerror("Fehler", f"ArkAscended.exe nicht gefunden.\nBitte 'ShooterGame_Linux' und 'wine_prefix' in ccm.ini prüfen.\n{SHOOTER_GAME}")
        return False
    env = os.environ.copy()
    env["WINEPREFIX"] = WINE_PREFIX
    try:
        subprocess.Popen([wine_cmd, exe], env=env, start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as e:
        messagebox.showerror("Fehler", f"Wine-Start fehlgeschlagen:\n{e}")
        return False


def launch_ark():
    global _autosave_offered

    method = LAUNCH_METHOD.lower().strip()
    if method == "steam":
        success = _launch_via_steam_uri()
    elif method == "proton":
        success = _launch_via_proton()
    elif method == "wine":
        success = _launch_via_wine()
    else:
        messagebox.showerror("Fehler", f"Unbekannte Launch-Methode: '{method}'\nUnterstützt: steam, proton, wine")
        return

    if success:
        # Nach einem Start darf das AutoSave-Angebot wieder ausgelöst werden
        _autosave_offered = False
        show_info("ARK", f"ARK Client wurde über {method.upper()} gestartet.")


# ---------------------------------------------------------
# ARK vollständig beenden (Stop-Button)
# ---------------------------------------------------------
_STOP_GRACE = 6.0     # Sekunden für sauberes Beenden (SIGTERM / WM_CLOSE)
_STOP_FORCE = 4.0     # Sekunden nach hartem Kill, bevor aufgegeben wird


def _still_alive(procs):
    """Noch laufende Prozesse - Zombies gelten als beendet (nicht mehr startbar störend)."""
    alive = []
    for proc in procs:
        try:
            if proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE:
                alive.append(proc)
        except psutil.NoSuchProcess:
            continue
        except psutil.AccessDenied:
            alive.append(proc)
    return alive


def _terminate_ark_processes(procs):
    """Erst regulär beenden, dann hart abbrechen.

    psutil bildet das plattformabhängig ab: unter Linux SIGTERM -> SIGKILL,
    unter Windows zweimal TerminateProcess (ein "höfliches" WM_CLOSE bietet
    psutil nicht - bei hängenden Prozessen hilft es ohnehin selten).

    Liefert (beendet, übrig, verweigert).
    """
    pending, denied = [], []
    for proc in procs:
        try:
            # Kurz vor dem Beenden erneut prüfen: schützt vor veralteten
            # Daten und davor, einen fremden Prozess zu beenden.
            info = proc.as_dict(attrs=['name', 'exe', 'cmdline'])
        except psutil.NoSuchProcess:
            continue
        except psutil.AccessDenied:
            denied.append(proc)
            continue

        if not _is_ark_process(info.get('name'), info.get('exe'), info.get('cmdline')):
            print(f"Übersprungen: PID {proc.pid} ist kein ARK-Prozess.", file=sys.stderr)
            continue

        try:
            print(f"Beende PID {proc.pid} ({_proc_label(proc)})", file=sys.stderr)
            proc.terminate()
            pending.append(proc)
        except psutil.NoSuchProcess:
            continue
        except psutil.AccessDenied:
            denied.append(proc)
        except Exception:
            pending.append(proc)

    gone, alive = psutil.wait_procs(pending, timeout=_STOP_GRACE)

    if alive:
        for proc in alive:
            try:
                proc.kill()
            except psutil.NoSuchProcess:
                continue
            except psutil.AccessDenied:
                denied.append(proc)
            except Exception:
                pass
        gone2, alive = psutil.wait_procs(alive, timeout=_STOP_FORCE)
        gone = list(gone) + list(gone2)

    return gone, _still_alive(alive), denied


def _proc_detail(proc):
    """Zeile für den Bestätigungsdialog: PID, Name und Exe-Pfad (gekürzt)."""
    name = _proc_label(proc)
    try:
        exe = proc.exe()
    except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
        exe = ""
    if exe and os.path.basename(exe).lower() != name.lower():
        if len(exe) > 60:
            exe = "…" + exe[-59:]
        return f"  • PID {proc.pid}  {name}  ({exe})"
    return f"  • PID {proc.pid}  {name}"


def stop_ark():
    """Alle ARK-Prozesse beenden - auch Reste, die einen Neustart blockieren."""
    global _ark_was_running, _autosave_offered

    procs = _ark_processes()
    if not procs:
        show_info("ARK beenden", "Es läuft kein ARK-Prozess.")
        return

    detail = "\n".join(_proc_detail(p) for p in procs[:10])
    if len(procs) > 10:
        detail += f"\n  … und {len(procs) - 10} weitere"

    if not messagebox.askyesno(
        "ARK beenden",
        f"{len(procs)} ARK-Prozess(e) gefunden:\n\n{detail}\n\n"
        "Noch nicht gespeicherter Spielfortschritt geht verloren.\n"
        "Alle ARK-Prozesse wirklich beenden?"
    ):
        return

    btn_stop.config(state="disabled")
    btn_launch.config(state="disabled")
    resource_label.config(text="●  Beende ARK …", foreground=AMBER)
    root.update_idletasks()

    try:
        gone, alive, denied = _terminate_ark_processes(procs)
        # Gewolltes Beenden: kein AutoSave-Angebot für dieses "Spielende"
        _ark_was_running = False
        _autosave_offered = True
    finally:
        btn_stop.config(state="normal")
        btn_launch.config(state="normal")

    _set_status_label(*_ark_status())

    if not alive and not denied:
        show_info(
            "ARK beendet",
            f"ARK wurde vollständig beendet ({len(gone)} Prozess(e)).\n\n"
            "Der Client kann jetzt neu gestartet werden."
        )
        return

    lines = [f"  • PID {p.pid}  {_proc_label(p)}" for p in alive]
    lines += [f"  • PID {p.pid}  {_proc_label(p)}  (kein Zugriff)" for p in denied]
    hint = ""
    if denied:
        hint = ("\n\nFehlende Rechte: CCM unter Windows als Administrator starten"
                if IS_WINDOWS else
                "\n\nFehlende Rechte: CCM mit den Rechten des ARK-Benutzers starten")
    messagebox.showerror(
        "ARK läuft weiter",
        f"{len(alive) + len(denied)} Prozess(e) konnten nicht beendet werden:\n\n"
        + "\n".join(lines) + hint
    )


# ---------------------------------------------------------
# Automatische Sicherung nach Spielende
# ---------------------------------------------------------
def _auto_save_name():
    """Backup-Name für AutoSave - erfüllt die Mindestlänge von 10 Zeichen."""
    today = datetime.date.today().strftime("%Y-%m-%d")
    counter = 1
    while True:
        candidate = f"{today} #{counter} AutoSave"
        if not os.path.exists(os.path.join(SAVES_DIR, f"{candidate}.zip")):
            return candidate
        counter += 1


def _offer_autosave():
    answer = messagebox.askyesno("Spiel beendet", "Möchten Sie die aktuelle ARK-Konfiguration sichern?")
    if answer:
        create_backup(_auto_save_name())


def _detect_ark_exit(running):
    """Übergang läuft -> läuft nicht erkennen und AutoSave anbieten."""
    global _ark_was_running, _autosave_offered

    if running:
        _ark_was_running = True
        _autosave_offered = False
    elif _ark_was_running:
        _ark_was_running = False
        if not _autosave_offered:
            _autosave_offered = True
            root.after(1500, _offer_autosave)


# ---------------------------------------------------------
# Systemressourcen anzeigen
# ---------------------------------------------------------
# Namen, unter denen der ARK-Client als Prozess auftritt
_ARK_EXE_NAMES = {"arkascended", "arkascended.exe", "shootergame.exe"}


def _is_ark_process(name, exe, cmdline):
    """Prüft, ob ein Prozess der ARK-Client ist.

    Es zählen nur Prozessname, Exe-Pfad und argv[0]. Grund: Steam-Runtime-
    Wrapper (srt-bwrap, pv-adverb, reaper) übergeben die KOMPLETTE
    Kind-Kommandozeile als eigene Argumente - der ARK-Pfad steht dort also
    mitten in argv. Würde man alle Argumente prüfen, hielte man diese Wrapper
    für ARK und der Stop-Button würde Steam-Infrastruktur beenden.

    Für Proton/Wine genügt der Name: Wine setzt den Prozessnamen auf den
    Windows-Exe-Namen ("ArkAscended.exe").
    """
    def base_of(value):
        return value.replace("\\", "/").rsplit("/", 1)[-1].strip().lower()

    for value in (name, exe):
        base = base_of(value or "")
        if not base:
            continue
        if base in _ARK_EXE_NAMES or "arkascended" in base or base.startswith("shootergame"):
            return True

    if cmdline:
        if base_of(cmdline[0] or "") in _ARK_EXE_NAMES:
            return True

    return False


def _protected_pids():
    """Eigene PID und alle Vorfahren - dürfen niemals beendet werden.

    Sicherheitsnetz: Selbst wenn die Erkennung einmal zu weit greift, kann CCM
    nicht sich selbst oder den Prozess beenden, aus dem es gestartet wurde
    (Shell, Desktop-Starter, Skript).
    """
    protected = {os.getpid()}
    try:
        for parent in psutil.Process().parents():
            protected.add(parent.pid)
    except (psutil.Error, OSError):
        pass
    return protected


def _ark_processes():
    """Alle laufenden ARK-Client-Prozesse liefern, auch Reste im Hintergrund.

    Wird von Statusanzeige, AutoSave-Watcher, Sicherungs-Sperre und dem
    Stop-Button genutzt, damit überall dieselbe Erkennung greift.
    """
    found = []
    protected = _protected_pids()
    for proc in psutil.process_iter(['name', 'exe', 'cmdline']):
        try:
            if proc.pid in protected:
                continue
            if _is_ark_process(proc.info['name'], proc.info['exe'], proc.info['cmdline']):
                found.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
        except Exception:
            continue
    return found


def _proc_label(proc):
    """Anzeigename für Dialoge.

    Unter Proton/Wine heißt der ARK-Prozess nicht selten "GameThread" o. ä. -
    dann hilft der Exe-Name aus argv[0] weiter ("ArkAscended.exe").
    """
    try:
        name = proc.name()
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        name = "unbekannt"

    lowered = (name or "").lower()
    if "arkascended" in lowered or "shootergame" in lowered:
        return name

    try:
        cmdline = proc.cmdline()
    except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
        cmdline = []
    if cmdline:
        base = os.path.basename(cmdline[0].replace("\\", "/"))
        if base and base.lower() != lowered:
            return f"{name} ({base})" if name else base

    return name or "unbekannt"


_ark_cpu_procs = {}     # PID -> psutil.Process, hält die cpu_percent-Baseline


def _ark_status():
    """Ein Prozess-Scan: (läuft, CPU%, RAM-MB) über ALLE ARK-Prozesse.

    Zwei Fallen, die hier bewusst umgangen werden:

    1. cpu_percent() ohne vorherigen Aufruf liefert 0.0 %, weil psutil einen
       Referenzpunkt braucht. Die Process-Objekte werden deshalb in
       _ark_cpu_procs gemerkt und wiederverwendet; beim ersten Sehen wird mit
       kurzem Messintervall sofort ein echter Wert ermittelt.
    2. Nicht nur den ersten Treffer auswerten: nach einem Absturz bleiben
       hängende Restprozesse übrig, die (kleinere PID) zuerst gefunden werden
       und 0 % CPU zeigen, während das eigentliche Spiel weiterläuft. Daher
       werden CPU und RAM über alle gefundenen ARK-Prozesse summiert.
    """
    procs = _ark_processes()
    if not procs:
        _ark_cpu_procs.clear()
        return False, 0.0, 0.0

    total_cpu = 0.0
    total_ram = 0.0
    seen = set()

    for proc in procs:
        seen.add(proc.pid)
        try:
            tracked = _ark_cpu_procs.get(proc.pid)
            # Neuer Prozess (oder PID neu vergeben: process_iter liefert dann
            # ein anderes Objekt) -> Referenzpunkt setzen und den bereits
            # gemessenen Wert direkt verwenden.
            if tracked is None or tracked is not proc:
                total_cpu += proc.cpu_percent(interval=0.1)
                _ark_cpu_procs[proc.pid] = proc
            else:
                total_cpu += tracked.cpu_percent(interval=None)
            total_ram += proc.memory_info().rss / (1024 * 1024)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            _ark_cpu_procs.pop(proc.pid, None)
            continue

    for pid in [p for p in _ark_cpu_procs if p not in seen]:
        _ark_cpu_procs.pop(pid, None)

    return True, total_cpu, total_ram


def _fmt_ram(mb):
    """RAM lesbar machen - ARK braucht mehrere GB."""
    if mb >= 1024:
        return f"{mb / 1024:.1f} GB"
    return f"{mb:.0f} MB"


def _set_status_label(running, cpu=0.0, ram=0.0):
    """Statuszeile in der ARK-Client-Karte aktualisieren.

    CPU wird wie in top/htop angezeigt: 100 % = eine volle CPU, auf
    Mehrkernern also auch mehr als 100 %. Der Wert in Klammern ist der Anteil
    an der Gesamtleistung der Maschine.
    """
    if running:
        cores = psutil.cpu_count(logical=True) or 1
        resource_label.config(
            text=(f"●  läuft | CPU: {cpu:.1f}% ({cpu / cores:.1f}% gesamt) "
                  f"| RAM: {_fmt_ram(ram)}"),
            foreground=ACCENT)
    else:
        resource_label.config(text="○  ARK läuft nicht.", foreground=MUTED)


# ---------------------------------------------------------
# Sicherungsverzeichnis öffnen
# ---------------------------------------------------------
def open_save_dir():
    if platform.system() == "Windows":
        os.startfile(SAVES_DIR)
    else:
        subprocess.Popen(["xdg-open", SAVES_DIR])


# ---------------------------------------------------------
# Icon-Erzeugung (PNG, ohne externe Dateien)
# ---------------------------------------------------------
class _IconCanvas:
    def __init__(self, size=24, clear=(0, 0, 0, 0)):
        self.s = size
        self.px = [[clear] * size for _ in range(size)]

    def set(self, x, y, c):
        if 0 <= x < self.s and 0 <= y < self.s:
            self.px[y][x] = c

    def hline(self, x1, x2, y, c):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            self.set(x, y, c)

    def vline(self, x, y1, y2, c):
        for y in range(min(y1, y2), max(y1, y2) + 1):
            self.set(x, y, c)

    def rect(self, x1, y1, x2, y2, c):
        for y in range(y1, y2 + 1):
            for x in range(x1, x2 + 1):
                self.set(x, y, c)

    def rrect(self, x1, y1, x2, y2, r, c):
        for y in range(y1, y2 + 1):
            for x in range(x1, x2 + 1):
                dx = max(x1 + r - x, x - (x2 - r), 0)
                dy = max(y1 + r - y, y - (y2 - r), 0)
                if dx * dx + dy * dy <= r * r:
                    self.set(x, y, c)

    def circle(self, cx, cy, r, c):
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    self.set(x, y, c)

    def tri(self, p1, p2, p3, c):
        (x1, y1), (x2, y2), (x3, y3) = p1, p2, p3
        xs = [max(0, min(self.s - 1, int(v))) for v in (x1, x2, x3)]
        ys = [max(0, min(self.s - 1, int(v))) for v in (y1, y2, y3)]
        for y in range(max(0, min(ys)), min(self.s, max(ys) + 1)):
            for x in range(max(0, min(xs)), min(self.s, max(xs) + 1)):
                def sign(ax, ay, bx, by):
                    return (x - bx) * (ay - by) - (ax - bx) * (y - by)
                d1 = sign(x1, y1, x2, y2)
                d2 = sign(x2, y2, x3, y3)
                d3 = sign(x3, y3, x1, y1)
                has_neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
                has_pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
                if not (has_neg and has_pos):
                    self.set(x, y, c)

    def arc(self, cx, cy, r, a0, a1, width, c):
        for a in range(int(min(a0, a1)), int(max(a0, a1))):
            rad = math.radians(a)
            for t in range(int(width * 2) + 1):
                rr = r - width / 2 + t * (width / int(width * 2) / 1)
                x = int(round(cx + rr * math.cos(rad)))
                y = int(round(cy + rr * math.sin(rad)))
                self.set(x, y, c)


def _png_pixels(px):
    """RGBA-Pixelmatrix -> PNG-Bytes (beliebige Groesse)."""
    h, w = len(px), len(px[0])

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(
        b"\x00" + b"".join(struct.pack("4B", *p) for p in row) for row in px
    )
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw))
            + chunk(b"IEND", b""))


def _png_bytes(canvas):
    return _png_pixels(canvas.px)


def _png_decode(data):
    """PNG-Bytes oder Base85-PNG-Text als RGBA-Pixelmatrix lesen.

    Unterstuetzt die in den Assets vorkommenden Varianten: 8 Bit, Truecolor
    und Truecolor+Alpha, Filter 0-4.  Eingebettete Assets liegen als
    Base85-Text in ASSET_PNG vor; Dateien werden als rohe PNG-Bytes
    uebergeben.
    """
    if isinstance(data, str):
        data = base64.b85decode(data.encode("ascii"))
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("kein PNG")
    pos, w, h, idat, ct = 8, None, None, bytearray(), None
    while pos < len(data):
        (ln,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + ln]
        if tag == b"IHDR":
            w, h, depth, ct = struct.unpack(">IIBB", body[:10])
        elif tag == b"IDAT":
            idat += body
        pos += 12 + ln
    if depth != 8 or ct not in (2, 6):
        raise ValueError("nicht unterstuetztes PNG-Format")
    bpp = 4 if ct == 6 else 3
    raw = zlib.decompress(bytes(idat))
    stride = w * bpp
    rows, prev, p = [], bytearray(stride), 0
    for _ in range(h):
        flt = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if flt == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif flt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif flt == 3:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif flt == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b, c = prev[i], prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        prev = line
        rows.append(bytes(line))
    if bpp == 3:                      # auf RGBA ergänzen
        rows = [b"".join(row[x:x + 3] + b"\xff" for x in range(0, stride, 3))
                for row in rows]
    return [tuple(row[x:x + 4] for x in range(0, w * 4, 4)) for row in rows]


def _load_png_px(path):
    """PNG-Datei als RGBA-Pixelmatrix lesen (siehe _png_decode)."""
    return _png_decode(open(path, "rb").read())


def _scale_to_width(px, width):
    """Pixelmatrix per Nearest Neighbour auf `width` skalieren (Hoehe proportional).

    Horizontal zyklisch gemappt: ein nahtloses Quelldatum bleibt nahtlos.
    """
    h, w = len(px), len(px[0])
    nh = max(1, round(h * width / w))
    return [[px[y * h // nh][round(x * w / width) % w] for x in range(width)]
            for y in range(nh)]


def _make_seamless(px, blend):
    """Kachel durch Kreuzblende am Nahtbereich nahtlos machen.

    Die letzten `blend` Spalten des Quellbilds werden mit den jeweils
    `blend` Spalten weiter links ueberblendet; die rechte Kante des
    Ergebnisses geht dadurch direkt in die linke ueber (benachbarte
    Spalten des Quelldatums treffen aufeinander).
    """
    w = len(px[0])
    if blend <= 0 or 2 * blend >= w:
        return px
    w2 = w - blend
    out = []
    for row in px:
        new = list(row[:w2])
        for u in range(blend):
            x = w2 - blend + u
            new[x] = _lerp_px(row[x], row[x + blend], (u + 1) / blend)
        out.append(new)
    return out


def _hex(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def _build_icon(kind, color):
    c = _hex(color)
    bg = (0, 0, 0, 0)
    cv = _IconCanvas(24, bg)
    if kind == "save":
        cv.rrect(4, 4, 19, 19, 3, c)
        cv.rect(7, 5, 16, 9, bg)
        cv.circle(12, 15, 3, bg)
    elif kind == "folder":
        cv.rrect(3, 5, 11, 10, 2, c)
        cv.rrect(3, 8, 20, 19, 2, c)
    elif kind == "restore":
        cv.arc(12, 13, 6.5, 60, 300, 2.5, c)
        a = math.radians(300)
        px, py = 12 + 6.5 * math.cos(a), 13 + 6.5 * math.sin(a)
        dx, dy = -math.sin(a), math.cos(a)
        tip = (px + 7 * dx, py + 7 * dy)
        b1 = (px - 4.0 * dy, py + 4.0 * dx)
        b2 = (px + 4.0 * dy, py - 4.0 * dx)
        cv.tri(tip, b1, b2, c)
    elif kind == "copy":
        cv.rrect(3, 3, 13, 13, 2, c)
        cv.rect(11, 11, 15, 15, bg)
        cv.rrect(13, 13, 21, 21, 2, c)
    elif kind == "play":
        cv.tri((7, 5), (7, 19), (19, 12), c)
    elif kind == "stop":
        cv.rrect(5, 5, 18, 18, 3, c)
        cv.rect(9, 9, 14, 14, bg)
    elif kind == "info":
        cv.circle(12, 6, 2, c)
        cv.rrect(9, 10, 15, 19, 2, c)
    return _png_bytes(cv)


# ---------------------------------------------------------
# GUI (modernisiert mit ttk, Dark Theme + Icons)
# ---------------------------------------------------------
BG, PANEL, PANEL2, ENTRY_BG, BORDER, TEXT, MUTED = "#141a17", "#1d2420", "#28322c", "#101512", "#33403a", "#e6efe8", "#8fa196"
ACCENT, ACCENT_HOV, ACCENT_PRS, ACCENT_DARK, AMBER, ON_ACCENT = "#8bc34a", "#9ad45c", "#79ad41", "#4c6b30", "#e0b34d", "#10190c"
DANGER = "#e0574d"
_FONT = "Segoe UI" if platform.system() == "Windows" else "DejaVu Sans"


def F(size, bold=False):
    return (_FONT, size, "bold" if bold else "normal")


if IS_WINDOWS:
    # High-DPI: sonst skaliert Tk unter Windows unscharf/zu klein
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

root = tk.Tk()
root.title("ARK ASA - Client Configuration Manager (CCM)")
root.configure(bg=BG)
root.resizable(False, False)

style = ttk.Style()
style.theme_use("clam")
style.configure(".", background=BG, foreground=TEXT, font=F(10))
style.configure("TFrame", background=BG)
style.configure("TLabel", background=BG, foreground=TEXT)
style.configure("Header.TLabel", font=F(16, True))
style.configure("Sub.TLabel", font=F(9), foreground=MUTED)
style.configure("Section.TLabel", font=F(9, True), foreground=MUTED, background=PANEL)
style.configure("Status.TLabel", font=F(10), background=PANEL)
style.configure("Warn.TLabel", font=F(9), foreground=AMBER, background=PANEL)
style.configure("TEntry", fieldbackground=ENTRY_BG, foreground=TEXT, insertcolor=TEXT, bordercolor=BORDER, lightcolor=ENTRY_BG, darkcolor=ENTRY_BG, padding=6)
style.configure("TCombobox", fieldbackground=ENTRY_BG, background=PANEL2, foreground=TEXT, arrowcolor=ACCENT, bordercolor=BORDER, lightcolor=ENTRY_BG, darkcolor=ENTRY_BG, insertcolor=TEXT)
style.map("TCombobox", fieldbackground=[("readonly", ENTRY_BG)])
style.configure("TButton", background=PANEL2, foreground=TEXT, bordercolor=BORDER, focusthickness=0, padding=(14, 8), font=F(10))
style.map("TButton", background=[("active", "#31403a"), ("pressed", ACCENT_DARK)], foreground=[("disabled", MUTED)])
style.configure("Primary.TButton", background=ACCENT, foreground=ON_ACCENT, font=F(10, True))
style.map("Primary.TButton", background=[("active", ACCENT_HOV), ("pressed", ACCENT_PRS)])

try:
    ICONS = {
        "save": tk.PhotoImage(data=_build_icon("save", ON_ACCENT)),
        "folder": tk.PhotoImage(data=_build_icon("folder", ACCENT)),
        "restore": tk.PhotoImage(data=_build_icon("restore", ACCENT)),
        "copy": tk.PhotoImage(data=_build_icon("copy", ACCENT)),
        "info": tk.PhotoImage(data=_build_icon("info", ACCENT)),
        "play": tk.PhotoImage(data=_build_icon("play", ACCENT)),
        "stop": tk.PhotoImage(data=_build_icon("stop", DANGER)),
    }
except tk.TclError:
    ICONS = {}
    print("Hinweis: PNG-Icons werden von diesem Tk nicht unterstützt – GUI läuft ohne Icons.", file=sys.stderr)


def _card(parent):
    return tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)


def _section_label(card, text):
    lbl = ttk.Label(card, text=text, style="Section.TLabel", anchor="w")
    lbl.grid(row=0, column=0, columnspan=3, sticky="we", padx=14, pady=(10, 0))
    return lbl


# ---------------------------------------------------------
# Info-Dialog, der sich selbst schließt
# ---------------------------------------------------------
_INFO_TIMEOUT_MS = 10000        # reine Info-Meldungen schließen nach 10 Sekunden
_info_dialog = None


def show_info(title, message, timeout_ms=_INFO_TIMEOUT_MS):
    """Info-Dialog mit nur "OK", der sich nach timeout_ms selbst schließt.

    Ersetzt messagebox.showinfo() für reine Erfolgs-/Hinweismeldungen: kein
    Klick nötig, der Benutzer kann sofort weiterarbeiten (nicht modal).
    Entscheidungen (askyesno) und Fehler (showerror) bleiben bei messagebox,
    weil dort eine Reaktion erforderlich ist.
    """
    global _info_dialog

    # Offene Meldung schließen, damit sich Hinweise nicht stapeln
    if _info_dialog is not None:
        try:
            _info_dialog.destroy()
        except tk.TclError:
            pass
        _info_dialog = None

    win = tk.Toplevel(root)
    win.title(title)
    win.configure(bg=PANEL)
    win.transient(root)
    win.resizable(False, False)

    frame = tk.Frame(win, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
    frame.pack(fill="both", expand=True)

    tk.Label(frame, text=title, bg=PANEL, fg=TEXT, font=F(11, True),
             anchor="w").pack(fill="x", padx=18, pady=(14, 4))
    tk.Label(frame, text=message, bg=PANEL, fg=TEXT, font=F(10), justify="left",
             anchor="w", wraplength=430).pack(fill="x", padx=18)

    seconds = max(1, int(timeout_ms / 1000))

    def hint_text(rest):
        return f"Schließt automatisch in {rest} Sekunde{'n' if rest != 1 else ''} …"

    hint = tk.Label(frame, text=hint_text(seconds),
                    bg=PANEL, fg=MUTED, font=F(8), anchor="w")
    hint.pack(fill="x", padx=18, pady=(8, 0))

    def close(*_args):
        global _info_dialog
        if _info_dialog is win:
            _info_dialog = None
        try:
            win.destroy()
        except tk.TclError:
            pass

    def countdown(rest):
        if rest > 0:
            hint.config(text=hint_text(rest))
            win.after(1000, countdown, rest - 1)

    ttk.Button(frame, text="OK", style="Primary.TButton",
               command=close).pack(fill="x", padx=18, pady=(10, 14))

    win.protocol("WM_DELETE_WINDOW", close)
    win.bind("<Return>", close)
    win.bind("<Escape>", close)

    # mittig über dem Hauptfenster positionieren
    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    x = root.winfo_rootx() + max(0, (root.winfo_width() - w) // 2)
    y = root.winfo_rooty() + max(0, (root.winfo_height() - h) // 3)
    win.geometry(f"+{x}+{y}")
    win.lift()

    _info_dialog = win
    win.after(timeout_ms, close)
    win.after(1000, countdown, seconds - 1)


# ---------------------------------------------------------
# Backup-Info: lokale ZIP-Vorschau und optionale CurseForge/CFWidget-
# Metadaten (ehemals backup_info.py, in ccm.py integriert).
# Die ZIP wird nie entpackt. Spieler, Karten und Mod-IDs kommen aus
# ausgewaehlten Eintraegen; online werden ausschliesslich numerische
# Mod-IDs abgefragt.
# ---------------------------------------------------------
CFWIDGET_URL = "https://api.cfwidget.com/ark-survival-ascended/mods/{id}"
CURSEFORGE_SEARCH = (
    "https://www.curseforge.com/ark-survival-ascended/search?class=mods&"
    "page=1&pageSize=20&sortBy=relevancy&search={id}"
)
CACHE_TTL = 24 * 60 * 60
ICON_CACHE_TTL = 7 * 24 * 60 * 60
MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_ICON_BYTES = 3 * 1024 * 1024


@dataclass(frozen=True)
class MapInfo:
    internal: str
    name: str
    last_played: bool = False
    sources: tuple[str, ...] = ()


@dataclass(frozen=True)
class BackupInfo:
    filename: str
    size: int
    entry_count: int
    config_source: str
    players: tuple[str, ...]
    maps: tuple[MapInfo, ...]
    mod_ids: tuple[int, ...]
    warnings: tuple[str, ...] = ()


@dataclass
class ModInfo:
    id: int
    title: str
    creator: str = ""
    description: str = ""
    created_at: str = ""
    updated_at: str = ""
    thumbnail: str = ""
    url: str = ""
    categories: tuple[str, ...] = ()
    version: str = ""
    error: str = ""
    warning: str = ""
    from_cache: bool = False
    offline: bool = False
    icon_data: bytes | None = field(default=None, repr=False)


# Interne ARK-Bezeichnungen auf die ueblichen Anzeigenamen abbilden.
MAP_NAMES = {
    "theisland": "The Island",
    "scorchedearth": "Scorched Earth",
    "aberration": "Aberration",
    "extinction": "Extinction",
    "thecenter": "The Center",
    "ragnarok": "Ragnarok",
    "valguero": "Valguero",
    "genesis": "Genesis",
    "genesis2": "Genesis: Part 2",
    "crystal isles": "Crystal Isles",
    "crystalisles": "Crystal Isles",
    "fjordur": "Fjordur",
    "lostcolony": "Lost Colony",
    "thevolcano": "The Volcano",
}


def map_key(internal: str) -> str:
    """Vergleichsschluessel ohne World-Partition-/Persistent-Suffix."""
    base = re.sub(r"_(?:WP|P)$", "", internal.strip(), flags=re.I)
    return base.casefold()


def map_display_name(internal: str) -> str:
    base = re.sub(r"_(?:WP|P)$", "", internal.strip(), flags=re.I)
    known = MAP_NAMES.get(base.casefold())
    if known:
        return known
    base = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", base)
    base = base.replace("_", " ").replace("-", " ").strip()
    return base[:1].upper() + base[1:] if base else internal


def _decode_ini(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace")


def _config_score(name: str) -> tuple:
    normalized = name.replace("\\", "/")
    parts = normalized.split("/")
    if parts[-1].casefold() != "gameusersettings.ini":
        return (999, 999, normalized)
    # Historischen Sicherungsordner und GameUserSettings~...-Dateien ausschliessen.
    if any("~" in part for part in parts):
        return (999, 999, normalized)
    priority = {
        "config/windows/gameusersettings.ini": 0,
        "config/linux/gameusersettings.ini": 1,
        "config/windowsnoeditor/gameusersettings.ini": 2,
        "config/gameusersettings.ini": 3,
    }.get(normalized.casefold(), 4)
    return (priority, len(parts), normalized)


def _select_config(infos: Iterable[ZipInfo]) -> ZipInfo | None:
    candidates = [i for i in infos if _config_score(i.filename)[0] < 999]
    return min(candidates, key=lambda i: _config_score(i.filename)) if candidates else None


def _save_stem(name: str) -> str | None:
    lower = name.casefold()
    for suffix in (".ark~new", ".ark_last", ".arkbak", ".ark"):
        if lower.endswith(suffix):
            return name[:-len(suffix)]
    return None


def _clean_map_stem(stem: str) -> str:
    previous = None
    while stem and stem != previous:
        previous = stem
        stem = re.sub(r"_\d{4}$", "", stem)
        stem = re.sub(
            r"_\d{2}\.\d{2}\.\d{4}_\d{2}\.\d{2}\.\d{2}$", "", stem)
    return stem


def _map_name_from_path(name: str) -> str | None:
    normalized = name.replace("\\", "/")
    parts = PurePosixPath(normalized).parts
    stem = _save_stem(parts[-1])
    if not stem:
        return None
    if len(parts) >= 3 and parts[0].casefold() == "savedarkslocal":
        return _clean_map_stem(stem) or parts[1]
    if len(parts) >= 2 and parts[0].casefold() == "savegames":
        return _clean_map_stem(stem)
    return None


def _read_fstring(data: bytes, offset: int) -> tuple[str | None, int]:
    """Eine begrenzte Unreal-FString lesen (UTF-8 oder UTF-16LE)."""
    if offset < 0 or offset + 4 > len(data):
        return None, offset
    length = struct.unpack_from("<i", data, offset)[0]
    if length == 0:
        return "", offset + 4
    if length > 0:
        if length > 257 or offset + 4 + length > len(data):
            return None, offset
        raw = data[offset + 4:offset + 4 + length]
        if not raw.endswith(b"\0"):
            return None, offset
        try:
            return raw[:-1].decode("utf-8"), offset + 4 + length
        except UnicodeDecodeError:
            return None, offset
    count = -length
    if count > 128 or offset + 4 + count * 2 > len(data):
        return None, offset
    raw = data[offset + 4:offset + 4 + count * 2]
    if not raw.endswith(b"\0\0"):
        return None, offset
    try:
        return raw[:-2].decode("utf-16le"), offset + 4 + count * 2
    except UnicodeDecodeError:
        return None, offset


def _plausible_player(value: str | None) -> bool:
    return bool(
        value and len(value) <= 64 and value not in {
            "None", "PlayerName", "StrProperty", "RedpointEOS"
        }
        and all(c.isprintable() for c in value)
        and not value.startswith("/")
        and not value.endswith("Property")
    )


def player_names_in_bytes(data: bytes) -> set[str]:
    """PlayerName-StrProperty-Werte aus serialisierten ARK-Daten lesen."""
    names: set[str] = set()
    for match in re.finditer(b"PlayerName\x00", data):
        key_offset = match.start() - 4
        if key_offset < 0 or key_offset + 4 > len(data):
            continue
        if struct.unpack_from("<i", data, key_offset)[0] != 11:
            continue
        property_type, position = _read_fstring(data, match.end())
        if property_type != "StrProperty":
            continue
        # Bei ARK stehen zwischen Property-Typ und Wert neun Metadaten-Bytes.
        # Die weiteren Offsets sind Toleranz fuer aeltere/abweichende Serialisierungen.
        for skip in (9, 0, 4, 8, 12, 16):
            value, _end = _read_fstring(data, position + skip)
            if _plausible_player(value):
                names.add(value)
                break
    return names


def player_names_in_stream(stream: BinaryIO) -> set[str]:
    """Wie player_names_in_bytes, aber mit begrenztem Speicherverbrauch."""
    names: set[str] = set()
    tail = b""
    while True:
        chunk = stream.read(1024 * 1024)
        if not chunk:
            break
        data = tail + chunk
        names.update(player_names_in_bytes(data))
        tail = data[-512:]
    return names


def _current_save_scores(info: ZipInfo, stem: str) -> tuple:
    parts = PurePosixPath(info.filename.replace("\\", "/")).parts
    folder = parts[-2].casefold() if len(parts) >= 2 else ""
    cleaned = _clean_map_stem(stem).casefold()
    expected = {folder, f"{folder}_wp"}
    if folder.endswith("_wp"):
        expected.add(folder[:-3])
    exact = cleaned in expected
    modified = cleaned != stem.casefold()
    # Kanonische Datei vor manuellen Sicherungen; danach ZIP-Datum abwaerts.
    rank = 0 if exact else 2 if modified else 1
    date = tuple(-v for v in info.date_time)
    return rank, date, len(info.filename), info.filename


def _player_scan_infos(infos: list[ZipInfo]) -> list[ZipInfo]:
    groups: dict[tuple, list[tuple[ZipInfo, str]]] = {}
    selected: list[ZipInfo] = []
    for info in infos:
        normalized = info.filename.replace("\\", "/")
        lower = normalized.casefold()
        if "~bkp" in lower:
            continue
        if lower.endswith((".arkprofile", ".arkprofile~new", ".arktribe")):
            selected.append(info)
            continue
        stem = _save_stem(normalized)
        if not stem or not lower.endswith((".ark", ".ark_last", ".ark~new")):
            continue
        parts = PurePosixPath(normalized).parts
        if not parts or parts[0].casefold() not in {"savedarkslocal", "savegames"}:
            continue
        parent = normalized.rsplit("/", 1)[0]
        identity = map_key(_clean_map_stem(stem))
        groups.setdefault((parent, identity), []).append((info, stem))
    for candidates in groups.values():
        selected.append(min(candidates,
                            key=lambda item: _current_save_scores(*item))[0])
    return selected


def read_backup_info(path: str | os.PathLike[str]) -> BackupInfo:
    """Spieler, Karten und ActiveMods aus einer ZIP lesen, ohne sie zu entpacken."""
    path = Path(path)
    warnings: list[str] = []
    players: dict[str, str] = {}
    maps: dict[str, dict] = {}
    mod_ids: list[int] = []
    config_source = ""

    def add_player(name: str) -> None:
        if _plausible_player(name):
            players.setdefault(name.casefold(), name)

    def add_map(internal: str, source: str, last: bool = False) -> None:
        if not internal:
            return
        key = map_key(internal)
        record = maps.setdefault(key, {
            "internal": internal, "sources": set(), "last": False,
        })
        record["sources"].add(source)
        record["last"] = record["last"] or last
        if last:
            record["internal"] = internal

    with ZipFile(path) as archive:
        infos = archive.infolist()
        config = _select_config(infos)
        if config is None:
            warnings.append("Keine aktuelle GameUserSettings.ini gefunden.")
        else:
            config_source = config.filename
            if config.file_size > MAX_JSON_BYTES:
                warnings.append("GameUserSettings.ini ist zu gross zum Lesen.")
            else:
                text = _decode_ini(archive.read(config))
                for line in text.splitlines():
                    if re.match(r"^\s*ActiveMods\s*=", line, re.I):
                        value = line.split("=", 1)[1]
                        for mod_id in re.findall(r"\d+", value):
                            number = int(mod_id)
                            if number not in mod_ids:
                                mod_ids.append(number)
                    elif re.match(r"^\s*PlayedMaps\s*=", line, re.I):
                        add_map(line.split("=", 1)[1].strip(), "PlayedMaps")
                    elif re.match(r"^\s*Last(?:Hosted)?MapPlayed\s*=", line, re.I):
                        add_map(line.split("=", 1)[1].strip(), "zuletzt", True)
                    elif re.match(r"^\s*agreedToTerms\s*=", line, re.I):
                        for name in re.findall(r'\("([^"]+)",\s*\d{4}\.', line):
                            add_player(name)

        for info in infos:
            internal = _map_name_from_path(info.filename)
            if internal:
                add_map(internal, "Spielstand")

        for info in _player_scan_infos(infos):
            try:
                with archive.open(info) as stream:
                    for name in player_names_in_stream(stream):
                        add_player(name)
            except (OSError, RuntimeError, BadZipFile, NotImplementedError) as exc:
                warnings.append(f"Spielerprofil nicht lesbar: {info.filename} ({exc})")

    if not players:
        warnings.append("Keine Spielernamen gefunden.")
    if not maps:
        warnings.append("Keine ARK-Karten gefunden.")
    if not mod_ids:
        warnings.append("Keine ActiveMods gefunden.")

    map_infos = tuple(sorted(
        (MapInfo(
            internal=record["internal"],
            name=map_display_name(record["internal"]),
            last_played=record["last"],
            sources=tuple(sorted(record["sources"])),
        ) for record in maps.values()),
        key=lambda item: (item.name.casefold(), item.internal.casefold()),
    ))
    return BackupInfo(
        filename=path.name,
        size=path.stat().st_size,
        entry_count=len(infos),
        config_source=config_source,
        players=tuple(sorted(players.values(), key=str.casefold)),
        maps=map_infos,
        mod_ids=tuple(mod_ids),
        warnings=tuple(warnings),
    )


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden += 1
        elif not self.hidden and tag in {"p", "br", "li", "h1", "h2", "h3", "div"}:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.hidden:
            self.hidden -= 1
        elif not self.hidden and tag in {"p", "li", "h1", "h2", "h3", "div"}:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def html_to_text(value: str, limit: int = 600) -> str:
    parser = _TextExtractor()
    parser.feed(value or "")
    text = re.sub(r"\s+", " ", " ".join(parser.parts)).strip()
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def format_date(value: str) -> str:
    value = value or ""
    if not value:
        return "unbekannt"
    try:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00")).strftime("%d.%m.%Y")
    except (ValueError, AttributeError):
        return value[:10]


def normalize_mod(mod_id: int, raw: dict) -> ModInfo:
    files = raw.get("files") or []
    updated = max((f.get("uploaded_at", "") for f in files), default="")
    download = raw.get("download") or {}
    updated = updated or download.get("uploaded_at", "") or raw.get("updated_at", "")
    members = raw.get("members") or raw.get("authors") or []
    creators = [m.get("username") or m.get("name") for m in members
                if isinstance(m, dict)]
    creators = [name for name in creators if name]
    urls = raw.get("urls") or {}
    description = raw.get("summary") or html_to_text(raw.get("description", ""))
    return ModInfo(
        id=mod_id,
        title=raw.get("title") or raw.get("name") or f"Mod {mod_id}",
        creator=", ".join(creators),
        description=html_to_text(description),
        created_at=raw.get("created_at", ""),
        updated_at=updated,
        thumbnail=raw.get("thumbnail") or (raw.get("logo") or {}).get("thumbnailUrl", ""),
        url=(urls.get("curseforge") or urls.get("project") or
             CURSEFORGE_SEARCH.format(id=mod_id)),
        categories=tuple(raw.get("categories") or ()),
        version=str(download.get("version") or ""),
    )


class RequestGate:
    """Einfacher gemeinsamer Mindestabstand fuer öffentliche API-Aufrufe."""

    def __init__(self, interval: float = 0.4):
        self.interval = interval
        self._next = 0.0
        self._lock = threading.Lock()

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            delay = max(0.0, self._next - now)
            self._next = max(now, self._next) + self.interval
        if delay:
            time.sleep(delay)


class _RetryLater(ValueError):
    pass


def _request(url: str, timeout: float, opener, gate: RequestGate | None,
             limit: int = MAX_JSON_BYTES) -> bytes:
    if gate:
        gate.wait()
    request = urllib.request.Request(
        url, headers={"User-Agent": "ARK-CCM/1.0 Backup-Info",
                      "Accept": "application/json, image/*;q=0.9, */*;q=0.1"})
    with opener(request, timeout=timeout) as response:
        status = (getattr(response, "status", None) or
                  (response.getcode() if hasattr(response, "getcode") else 200) or 200)
        data = response.read(limit + 1)
        if status == 202:
            raise _RetryLater("Projekt wird noch von CFWidget verarbeitet")
        return data


def _cache_file(cache_dir: str | os.PathLike[str] | None, mod_id: int,
                suffix: str) -> Path | None:
    return Path(cache_dir) / f"{mod_id}{suffix}" if cache_dir else None


def _read_mod_cache(path: Path | None) -> ModInfo | None:
    if not path or not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        fields = {key: value for key, value in raw.items()
                  if key in ModInfo.__dataclass_fields__}
        fields["categories"] = tuple(fields.get("categories", ()))
        fields["icon_data"] = None
        fields["from_cache"] = True
        fields["offline"] = False
        return ModInfo(**fields)
    except (OSError, ValueError, TypeError):
        return None


def _write_mod_cache(path: Path | None, info: ModInfo) -> None:
    if not path:
        return
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = asdict(info)
        raw.pop("icon_data", None)
        raw["from_cache"] = False
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
        os.replace(temporary, path)
    except OSError:
        pass


def fetch_mod_info(mod_id: int, cache_dir=None, *, force: bool = False,
                   timeout: float = 15.0, opener=None,
                   gate: RequestGate | None = None) -> ModInfo:
    """Mod-Metadaten mit 24-h-Cache und Offline-Fallback laden."""
    opener = opener or urllib.request.urlopen
    cache = _cache_file(cache_dir, mod_id, ".json")
    cached = _read_mod_cache(cache)
    if cached and not force:
        try:
            if time.time() - cache.stat().st_mtime < CACHE_TTL:
                return cached
        except OSError:
            pass

    error = ""
    try:
        raw = None
        for attempt in range(2):
            try:
                data = _request(CFWIDGET_URL.format(id=mod_id), timeout, opener, gate)
            except _RetryLater:
                if attempt == 0:
                    time.sleep(2)
                    continue
                raise ValueError("Mod ist bei CFWidget noch in Verarbeitung (HTTP 202)")
            if len(data) > MAX_JSON_BYTES:
                raise ValueError("Antwort zu gross")
            raw = json.loads(data)
            break
        info = normalize_mod(mod_id, raw)
        _write_mod_cache(cache, info)
        return info
    except (OSError, ValueError, TypeError, urllib.error.URLError) as exc:
        error = str(exc)

    if cached:
        cached.offline = True
        cached.warning = f"Offline; Cache verwendet. {error}".strip()
        return cached
    return ModInfo(
        id=mod_id, title=f"Mod {mod_id}", error=error or "Unbekannter Fehler",
        url=CURSEFORGE_SEARCH.format(id=mod_id),
    )


def fetch_mod_icon(info: ModInfo, cache_dir=None, *, timeout: float = 15.0,
                   opener=None) -> bytes | None:
    """PNG/GIF-Icon laden und sieben Tage cachen; andere Formate auslassen."""
    if (not info.thumbnail or
            urllib.parse.urlparse(info.thumbnail).scheme not in {"http", "https"}):
        return None
    opener = opener or urllib.request.urlopen
    cache = _cache_file(cache_dir, info.id, ".icon")
    cached_icon = None
    if cache and cache.is_file():
        try:
            cached_icon = cache.read_bytes()
            if (info.offline or
                    time.time() - cache.stat().st_mtime < ICON_CACHE_TTL):
                return cached_icon
        except OSError:
            cached_icon = None
    try:
        data = _request(info.thumbnail, timeout, opener, None, MAX_ICON_BYTES)
        if len(data) > MAX_ICON_BYTES:
            return None
        if not (data.startswith(b"\x89PNG\r\n\x1a\n") or
                data.startswith((b"GIF87a", b"GIF89a"))):
            return None
        if cache:
            try:
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_bytes(data)
            except OSError:
                pass
        return data
    except (OSError, ValueError, urllib.error.URLError):
        return cached_icon

# ---------------------------------------------------------
# Backup-Info-Dialog (ehemals backup_info_ui.py, in ccm.py integriert).
# Nicht modales Tk-Popup; Worker-Threads greifen niemals auf Tk zu.
# Farben/FONT identisch zum Theme oben.
# ---------------------------------------------------------
LINK = "#8fc7ff"
FONT = "Segoe UI" if os.name == "nt" else "DejaVu Sans"

class BackupInfoDialog:
    """Nicht modales Popup; Worker threads greifen niemals auf Tk zu."""

    def __init__(self, parent, path, cache_dir=None):
        self.parent = parent
        self.path = Path(path)
        self.cache_dir = cache_dir
        self.events = queue.Queue()
        self.rows = {}
        self.images = {}
        self.completed = 0
        self.total = 0
        self.closed = False

        self.win = tk.Toplevel(parent)
        self.win.title(f"Backup-Info – {self.path.name}")
        self.win.geometry("960x720")
        self.win.minsize(720, 520)
        self.win.configure(bg=BG)
        self.win.transient(parent)
        self.win.protocol("WM_DELETE_WINDOW", self.close)

        header = tk.Frame(self.win, bg=BG)
        header.pack(fill="x", padx=16, pady=(14, 6))
        tk.Label(header, text=self.path.name, bg=BG, fg=TEXT,
                 font=(FONT, 12, "bold"), anchor="w", wraplength=900).pack(fill="x")
        self.status = tk.Label(header, text="ZIP wird gelesen …", bg=BG, fg=MUTED,
                               anchor="w")
        self.status.pack(fill="x", pady=(4, 0))

        style = ttk.Style(self.win)
        style.configure("BackupInfo.TNotebook", background=BG, borderwidth=0,
                        bordercolor=BORDER, lightcolor=BG, darkcolor=BG)
        style.configure("BackupInfo.TNotebook.Tab", background=PANEL2,
                        foreground=TEXT, bordercolor=BORDER,
                        lightcolor=BORDER, darkcolor=BORDER,
                        font=(FONT, 10, "bold"), padding=(18, 8))
        style.map("BackupInfo.TNotebook.Tab",
                  background=[("selected", ACCENT), ("active", ACCENT_HOV)],
                  foreground=[("selected", ON_ACCENT), ("active", ON_ACCENT)],
                  bordercolor=[("selected", ACCENT), ("active", ACCENT_HOV)])
        self.notebook = ttk.Notebook(self.win, style="BackupInfo.TNotebook")
        self.notebook.pack(fill="both", expand=True, padx=16, pady=8)
        self.overview = tk.Frame(self.notebook, bg=BG)
        self.mods = tk.Frame(self.notebook, bg=BG)
        self.notebook.add(self.overview, text="Übersicht")
        self.notebook.add(self.mods, text="Mods")

        self.text = tk.Text(self.overview, bg=PANEL, fg=TEXT, wrap="word",
                            relief="flat", padx=16, pady=16,
                            insertbackground=TEXT, font=(FONT, 10))
        scroll = ttk.Scrollbar(self.overview, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        self.text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.text.tag_configure("heading", foreground=ACCENT,
                                font=(FONT, 11, "bold"), spacing1=12, spacing3=4)
        self.text.tag_configure("muted", foreground=MUTED)
        self.text.tag_configure("warning", foreground=AMBER)
        self.text.tag_configure("last", foreground=ACCENT, font=(FONT, 10, "bold"))

        self.mod_status = tk.Label(self.mods, text="Noch keine Mod-Liste geladen.",
                                   bg=BG, fg=MUTED, anchor="w")
        self.mod_status.pack(fill="x", padx=4, pady=(4, 6))
        self.canvas = tk.Canvas(self.mods, bg=BG, highlightthickness=0)
        bar = ttk.Scrollbar(self.mods, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=bar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.mod_frame = tk.Frame(self.canvas, bg=BG)
        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.mod_frame, anchor="nw")
        self.mod_frame.bind("<Configure>", self._update_scrollregion)
        self.canvas.bind("<Configure>", self._update_canvas_width)
        self.win.bind("<MouseWheel>", self._mousewheel)
        self.win.bind("<Button-4>", self._mousewheel)
        self.win.bind("<Button-5>", self._mousewheel)

        footer = tk.Frame(self.win, bg=BG)
        footer.pack(fill="x", padx=16, pady=(4, 12))
        tk.Label(footer, bg=BG, fg=MUTED, anchor="w",
                 text="Nur Mod-IDs werden online abgefragt; ZIP-Inhalte bleiben lokal. "
                      "Metadaten:").pack(side="left")
        link = tk.Label(footer, text="CFWidget / CurseForge", bg=BG, fg=LINK,
                        cursor="hand2")
        link.pack(side="left", padx=(4, 0))
        link.bind("<Button-1>", lambda _event: self._open_url("https://cfwidget.com/"))

        self.win.after(100, self._poll)
        threading.Thread(target=self._load, daemon=True).start()

    def _update_scrollregion(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _update_canvas_width(self, event):
        self.canvas.itemconfigure(self.canvas_window, width=event.width)
        wrap = max(200, event.width - 150)
        for row in self.rows.values():
            for key in ("meta", "description", "dates"):
                row[key].config(wraplength=wrap)

    def _mousewheel(self, event):
        if getattr(event, "num", None) == 4:
            direction = -1
        elif getattr(event, "num", None) == 5:
            direction = 1
        else:
            direction = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(direction, "units")
        return "break"

    @staticmethod
    def _open_url(url):
        if urllib.parse.urlparse(url).scheme in {"http", "https"}:
            webbrowser.open_new_tab(url)

    def _load(self):
        try:
            info = read_backup_info(self.path)
        except Exception as exc:
            self.events.put(("error", str(exc)))
            return
        self.events.put(("local", info))
        gate = RequestGate(0.4)

        def load_mod(mod_id):
            mod = fetch_mod_info(mod_id, self.cache_dir, gate=gate)
            mod.icon_data = fetch_mod_icon(mod, self.cache_dir)
            return mod

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = {pool.submit(load_mod, mod_id): mod_id
                       for mod_id in info.mod_ids}
            for future in as_completed(futures):
                mod_id = futures[future]
                try:
                    mod = future.result()
                except Exception as exc:
                    mod = ModInfo(
                        id=mod_id, title=f"Mod {mod_id}", error=str(exc),
                        url=CURSEFORGE_SEARCH.format(id=mod_id))
                self.events.put(("mod", mod))
        self.events.put(("done", None))

    def _poll(self):
        if self.closed:
            return
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "local":
                    self._show_local(payload)
                elif kind == "mod":
                    self._show_mod(payload)
                    self.completed += 1
                    self.mod_status.config(
                        text=f"{self.completed}/{self.total} Mods geladen")
                elif kind == "done":
                    self.mod_status.config(
                        text=(f"{self.completed}/{self.total} Mods geladen – fertig"
                              if self.total else "Keine ActiveMods gefunden."))
                elif kind == "error":
                    self.status.config(text=f"Fehler: {payload}", fg=DANGER)
                    self._show_error(payload)
        except queue.Empty:
            pass
        if not self.closed:
            self.win.after(100, self._poll)

    def _show_error(self, message):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("end", "Die Backup-Vorschau konnte nicht gelesen werden.\n\n",
                         "heading")
        self.text.insert("end", message, "warning")
        self.text.configure(state="disabled")
        self.mod_status.config(text="Keine Daten verfügbar.", fg=DANGER)

    def _show_local(self, info: BackupInfo):
        self.total = len(info.mod_ids)
        self.status.config(text=f"{info.entry_count} ZIP-Einträge · "
                                f"{info.size / 1024 / 1024:.1f} MiB · "
                                f"{self.total} ActiveMods")
        self.notebook.tab(self.mods, text=f"Mods ({self.total})")
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("end", "ZIP-DATEI\n", "heading")
        self.text.insert("end", f"{info.filename}\n{info.size} Bytes · "
                                f"{info.entry_count} Einträge\n")
        self.text.insert("end", f"Config: {info.config_source or 'nicht gefunden'}\n",
                         "muted")

        self.text.insert("end", "\nSPIELER\n", "heading")
        self.text.insert("end", ", ".join(info.players) or "Keine Namen gefunden.")
        self.text.insert("end", "\n\nKARTEN\n", "heading")
        if info.maps:
            for card in info.maps:
                self.text.insert("end", f"• {card.name}  [{card.internal}]")
                if card.last_played:
                    self.text.insert("end", "  – zuletzt gespielt", "last")
                self.text.insert("end", "\n")
        else:
            self.text.insert("end", "Keine Karten gefunden.")
        if info.warnings:
            self.text.insert("end", "\nHINWEISE\n", "heading")
            for warning in info.warnings:
                self.text.insert("end", f"• {warning}\n", "warning")
        self.text.configure(state="disabled")
        self._build_mod_rows(info.mod_ids)

    def _build_mod_rows(self, mod_ids):
        for child in self.mod_frame.winfo_children():
            child.destroy()
        self.rows.clear()
        for mod_id in mod_ids:
            row = tk.Frame(self.mod_frame, bg=PANEL, padx=12, pady=10)
            row.pack(fill="x", pady=3)
            icon = tk.Label(row, text="…", width=7, bg=PANEL, fg=MUTED)
            icon.grid(row=0, column=0, rowspan=4, sticky="n", padx=(0, 12))
            title = tk.Label(row, text=f"Mod {mod_id}", bg=PANEL, fg=TEXT,
                             font=(FONT, 11, "bold"), anchor="w", cursor="hand2")
            title.grid(row=0, column=1, sticky="we")
            meta = tk.Label(row, text="Metadaten werden geladen …", bg=PANEL,
                            fg=MUTED, anchor="w", wraplength=800, justify="left")
            meta.grid(row=1, column=1, sticky="we", pady=(3, 0))
            description = tk.Label(row, text="", bg=PANEL, fg=TEXT, anchor="w",
                                   wraplength=800, justify="left")
            description.grid(row=2, column=1, sticky="we", pady=(5, 0))
            dates = tk.Label(row, text=f"ID: {mod_id}", bg=PANEL, fg=MUTED,
                             anchor="w", wraplength=800, justify="left")
            dates.grid(row=3, column=1, sticky="we", pady=(5, 0))
            row.columnconfigure(1, weight=1)
            self.rows[mod_id] = {
                "icon": icon, "title": title, "meta": meta,
                "description": description, "dates": dates,
            }
        self.mod_status.config(text=f"0/{len(mod_ids)} Mods geladen")
        self._update_scrollregion()

    def _show_mod(self, info: ModInfo):
        row = self.rows.get(info.id)
        if not row:
            return
        url = info.url or CURSEFORGE_SEARCH.format(id=info.id)
        row["title"].config(text=info.title, fg=DANGER if info.error else TEXT)
        row["title"].bind("<Button-1>",
                          lambda _event, target=url: self._open_url(target))
        if info.error:
            row["meta"].config(text=info.error, fg=DANGER)
        else:
            details = []
            if info.creator:
                details.append(f"von {info.creator}")
            if info.categories:
                details.append(", ".join(info.categories))
            if info.warning:
                details.append(info.warning)
            row["meta"].config(text="  ·  ".join(details) or "Keine Details verfügbar",
                               fg=AMBER if info.warning else MUTED)
        row["description"].config(
            text=info.description or "Keine Beschreibung verfügbar.")
        version = f"  ·  Version {info.version}" if info.version else ""
        row["dates"].config(
            text=(f"Erstellt: {format_date(info.created_at)}  ·  "
                  f"Letztes Update: {format_date(info.updated_at)}"
                  f"{version}  ·  ID: {info.id}"))
        if info.icon_data:
            try:
                original = tk.PhotoImage(data=info.icon_data)
                factor = max(1, math.ceil(max(original.width(), original.height()) / 64))
                image = (original.subsample(factor, factor) if factor > 1 else original)
                # Bei Bildern interpretiert Tk width als Pixel, bei Text als Zeichen.
                row["icon"].config(image=image, text="", width=64)
                self.images[info.id] = (original, image)
            except tk.TclError:
                row["icon"].config(text="—", image="", width=7)
        else:
            row["icon"].config(text="—", image="", width=7)
        self._update_scrollregion()

    def close(self):
        self.closed = True
        self.win.destroy()


_current_dialog = None


def show_backup_info(parent, selected: str, saves_dir, cache_dir=None):
    """Auswahl validieren und genau ein Vorschau-Popup oeffnen."""
    global _current_dialog
    if not selected:
        messagebox.showerror("Backup-Info", "Bitte zuerst eine Sicherung auswählen.")
        return None
    filename = selected if selected.casefold().endswith(".zip") else f"{selected}.zip"
    if Path(filename).name != filename:
        messagebox.showerror("Backup-Info", "Ungültiger Sicherungsname.")
        return None
    base = Path(saves_dir).resolve()
    path = (base / filename).resolve()
    if path.parent != base or not path.is_file():
        messagebox.showerror("Backup-Info", f"Sicherung nicht gefunden:\n{path}")
        return None
    if _current_dialog is not None and not _current_dialog.closed:
        if _current_dialog.path == path:
            _current_dialog.win.lift()
            _current_dialog.win.focus_set()
            return _current_dialog
        _current_dialog.close()
    _current_dialog = BackupInfoDialog(parent, path, cache_dir)
    return _current_dialog


# ---------------------------------------------------------
# Animierter Dinosaurier (läuft langsam im Header hin und her)
# ---------------------------------------------------------
# ---------------------------------------------------------
# Sprite-Daten: 3 Bit je Pixel, Index 0 = transparent, 1..7 = RGB-Palette.
# Zeilen werden MSB-first gepackt und auf Byte-Grenzen aufgefuellt;
# danach zlib + Base85. Die Palette ist ein Hexstring aus je 6 Zeichen
# pro Farbe (RRGGBB), beginnend mit Index 1. Gemeinsame Vorlagen:
#   python3 tools/sprites.py export          # PNGs zum Bearbeiten
#   python3 tools/sprites.py import <png> --apply
# RGB-Vorlagen werden beim Import direkt auf hoechstens sieben Shape-
# Farben reduziert; ein ASCII-Zwischenformat ist nicht mehr noetig.
# ---------------------------------------------------------
_PACKED = {
    "BAUM_GROSS": (19, 26, "00d26a0084631c1c1c",
            "c-muNkj~u300e9&Ri@kk(ng*tlY$u-7$*T~uLK4j5bfy$r&GYRW&^2o29$=G!z%=#85cq9VK"
            "C`bnKT*Xj!Uj8Aa}sr#lVo+KmrW_?0_@+"),
    "BAUM_GROSS_2X": (38, 52, "00d26a0084631c1c1c",
            "c-muN0D{}O+dzl`0?a&BCIOLG4w%O~3BvW%YyfdnU|dxLAdguE##LDc<VqsAQw}gNoJ8TWc_"
            "O%z8W@c5aTzD!<MNQgO(C8;<-kC3Gf=rGURcI}#^n`4;UWhPFj5#7p>UA{78HXfs9d&AIM)X"
            "hy%%9zuLKZR3dRivrv+vgD0c=VrDQ@}vg81S%ew?@tQi9=A%T?oHo&;xWR}2y06fbW7zP2CR"
            "}IPl05&JaY5"),
    "BERG1_SPRITE": (48, 33, "00d26a0084631c1c1c",
            "c-qa-p$@_@5C&jK6BHO6mRu8-p!N(1uA2c22?jBN;T^EppM_+0A!ssz#_kOuybO0^gD?b^rJ"
            "4Bp_j<iX<3GOEwJv^8gC=<SOWNS!r$on^82Xk&ZZ}oU^IZiAol5B-SZ@qv3GGW+VMixpeXhi"
            "eCBHXb_a!}wbBb>s0>Y(~15?Zl7ggeAEX{<Nz6C60L%8=Tum?BNHGfG_L}Jeo<wLj-Oe)1dT"
            "5L5xDU$lwX6CHk;<TF2_AG;v-5JS0X4{vumk1zv7q*m6DCGeb5*}%0Yx_=`w_Ux0in0S}=aq"
            "b{2Yke2kN"),
    "BERG2_SPRITE": (48, 33, "00d26a0084631c1c1c",
            "c-muN7<s_#HkttA63+w#?{;njL#~>q4nqATm2I~@jSwQdOD3usd3#Lq^lX5NWGZ=TPV&r{6q"
            "E`TVfGaA^qdr^GbvbQ15^a4US-lG6(9){aRG@0r2xrk5D_VrDU*CAd1WArEV&7^+6N&bsjB7"
            ")L_q5_g>HaFE@~Qif{dNy=`qP0B*4}Q6A1!p1bU5eODB-4sseHV&^n+;ctLDWO*0@l86>ss0"
            "MH9ShUcW2DwAe{RYrqN@bUn90jLsY1w;^ujgA2HxK*w"),
    "BERG3_SPRITE": (48, 33, "00d26a0084631c1c1c",
            "c-muN7<s_#HkttA63+w#?{;njL#~>q4nqATm2I~@jSwQdOD3usd3#Lq^lX5NWGZ=TPV&r{6q"
            "E`TVfGaA^qdr^GbvbQ15^a4US-lG6(9){aRG@0r2xrk5D_VrDU*CAd1WArEV&7^+6N&bsjB7"
            ")L_q5_g>HaFE@~Qif{dNy=`qP0B*4}Q6A1!p1bU5eODB-4sseHV&^n+;ctLDWO*0@l86>ss0"
            "MH9ShUcW2DwAe{RYrqN@bUn90jLsY1w;^ujgA2HxK*w"),
    "BERG4_SPRITE": (79, 33, "00d26a0084631c1c1c",
            "c-qa<y^fne5CCAOxh~BKrMV6bRw$5CSUdqpJDlC{1SxXTA>F=1T1dq#Iyulqt2{u2wsx5)m8"
            "tH`%iIh<uJQmuvbF5DJIu`PX7k@ZqyEbOcTfMa_pZfw)NVj`T4%=V#sUo58sUP_X*Yh}+!a7"
            "mG=9zqCKPQ`Ahfi<8I(2nX~G){S)HtTm=t?r4X^68q5U4l!@L)Fl!6Hsy?kuy&~gNhJRndg+"
            "OBFIS50hJNCK4DHeDmDraZ(HY+n-&>uTKP$_-adY<U2V)+tM=72WgTr{KH3+uLuN^8uq8UQ-"
            "_WTyf;>)E3U9zZ{@KPZVv*Idkne>z1RD=&eC-)=Cskvj&!5GxQBgy_GD0R@vjCP^C6w(wwu+"
            "7j-Y9KJU#~Rl_IMX~;1?haAM4_WE@MtX%0u^`&$Y#>g4n7}i2GPu*quR*CMfwnM~c>P>okj("
            "q-BCMPH<Rk&rP!XxcO3qMyq=iEwetUGBt>jRub<5Bfo6rbRt7}KL=J&L+f@2U`n0J4Mhxt^>"
            "0Vvog#TK~G&&ot?Mv8d5*Rl>;4n#uLsb-M4sjU1UT;Zs8a2X}Hg^)%4#6=>A`OXNoQLCG??("
            "(@nmIpA;ZSqPOPIe}@53>0yJ1f&A~argW>^lP3^8cu-Za&p6c^#*mEFnI"),
    "BRONTOSAURUS_SPRITE": (153, 79, "857c5ca2987e81735c8b7d65453c325e54456f6451",
            "c-p;}UuauZ9LM{|7DI)NY-V!>wcW|}#cWNWb$jV#Ev$FVg9Ab2PVMS#Cp71#beJ%^Eq!RgB0"
            "_dD`Uk<4;j1F6JGbfG+EI!m><`0-b$2IO+*b5K(@4R)*3e$hNm@7MBwg-<;pTF=<dfg;{C?l"
            "_JHKC9+5h@^A#4%+;H%rOTLLSU2Mev1NTSX@Ibg-#s_4ZtA$8gU*?4m{81ieSgXK!^H6>*lr"
            "IR(2gV#QBkb9+*QdH=F+frm95k9j7RwM}c%M$5W%7X7Lk<-SiyTKB<a8P$!0;{x(@nK7(D>_"
            "3yw*r<cx7H<V<aZ~Hge4u+1pTq2mdKu~=UVD51*qrY?UtREq?b&kk)`UjXXzstvqY)^5zY@-"
            "0IRiwHo<AdWMeW81Yk)9HzRd!D`bt5#_hw;Ro!bKCUD|u1qyay?{kqjiA`wUCmU+3l%ijvqs"
            "O-9wymd3(>+;dnorF2+@YX6_My(UEy0YLQtWa#0z5~IOqzQAr`D9}jo7y$%T4m5jB=#YBn|j"
            "+wkPmF%!VWOtv1S8)i)-B5pihJ29XX>;>}sJ?@(fB3T*-I^64%lbvNlwEcy@uBV-Lrra_!nw"
            "r^3U$RrqywZkbd^;QsVgGdY+=GvGyJU>x9je$f2fLOcVkT*#=jESes8~&!a+|Oz<k^vS`^G!"
            ";EIT0Y4nicF`ck4j$HXt5GvU6GVv?Mmk6M&K8aB<Nt1Xy7FQ<98V=>tTR%v~c1v8eQ_lZcV~"
            "J(4^k4XHLb_Yc`wRC?vX?lu<ELvfquupAx-!r@JF{!&o^ZCgc~B+8Rb8>G;BshEH&mQHxuL`"
            "t5aq&-i{dGdTKDyo4~bpj*z-lN{ynQ`akyiM;gD3X$LoV?ub8zD~It|J<uhfW%y<s2EQFSe&"
            "0zi9xq%Sar;AL}fb$DEV4t~@zbEIcml+~VLk_0|g`Z|Kz99XqMF?iD5j5G%aMm$A7Pe+f`hG"
            "?S6n^cXeO*+AF1l9L|bm-e?ZnD}BMI{ZEuuL+rI-;QPyw*mBsMQDn}*251E)FAQ#B*9s;3me"
            "4H&#MNRlPK9RX_GNqC%4R2Y0EU2gjPt?)c2d1VBNWf7pVI1BHP)FJaN94lL@$FXVwU0a6kR}"
            "wGd<^K#T4TQsybP=Cp8Rok9P;7W(M6V(SDmjBMi`!~Qk)Tb15=0(Tjw(3={x3HEmxxgH1HGF"
            "y54VYY`Vxr)M?q+nLjUDNcBf;N=Pr!z-#v|jPx*B>@Rb^X~BWk~{~wcxT0DH*BfkdDl&yhQE"
            "8X(Ep{bz#X*$#Gs+;m91|A4lmMV6-`jjTF=Yw>PLg#U~x<xbRAIHe?Vu4!FHR?dgU>B-;HX3"
            "ug$73fzgP_B7vSC5#KZjV#1>iN@~@Dt_rGK;Dq!IG5g_z}?donHLLqOXOP+fAK9Q0flR`^25"
            "gk$QynAaH5<Zx`99D`BTIqzui*A2nkG-HR3d0ZsnFsY5c-}-ZZnxiK_2wqSEe3^(%=n?zZj;"
            "D&jLPv}8#xWa@$AMtX{oic23Y&{?JMVqPOi+#7;d@~<_Icfq&9%38psHNC?{_ubFXwdgebH1"
            "GE}{nF5TYIg^#7@jJ%`=<hBHeU|lr})m(m)hKr*4M%M%h-Ub$R#v+dTc=JqYhL@V*|T<izUo"
            "L2}%YwNXPG;B{aeMg)+5!fX(BKyi>{mPsx+p^A9DF)zL9(^JhlR)7@W68%#sGXXz0olM`jTP"
            "L?z#94d1p@3DMdr*ke(w|@h^@~4p"),
    "CARBONEMYS_SPRITE": (59, 26, "4c2f243a231c45251c593a3288645c331b14744f48",
            "c-mw7ZOMQIh~5AD0E_UpoBChC45kE@1|;Fz`TIaz`w7#0R1m`d|NsBjz`%UYTX)iIm6-|xP+"
            "|7}|G$4=5E8rDI^*Mn8R?&41~LBK{(<etCht6<%PP}Owj6*Nqr2^&P3}srfHm6+7I`9sS-0J"
            "<(N(#vvRKMsCb!B=gkygH$rGEbD-o@-nLA|*+!tcM^9{BopIsL1v&lP6$O|USbUXLsCU1kMO"
            "6NpQs)<FzJr$k%XW1>4MV>_>DS95a6kx*Kx&Mz(^WEZ^Ca$P6=~4ttm@#+%f5rT?NI#*Inkt"
            "imF2ID}ZvX#B_01-iX_q`zCeOd`02R0ScK?6N+HEIQCV8qn|L30z6Sn{T|HImCH&wQIs@pa&"
            "+U|h}>vzk)|M(UtyvfMZ0vLQ-puy5A`~Kq-pzxOeKRFPAuG`L_|KS0T&K!nq{~1t(b^kHge{"
            "x{h_7fq>nBT&nyN`kOp98~mBw_A+0|woXKp6*y?FeC}+cgc0`4fP`1+3doB82}7GBEzU!C2q"
            "R!1_rIA_f4g&Zip"),
    "DIMETRODON_SPRITE": (61, 26, "864d23b9a989696a42a36f4e8282534f4e2b92542a",
            "c-muNzz0|+IbacGRJHHKBFyQ3@}CQ)u*dw9|9>=K2+yD7X+QrGx+qio<o_z4ywGiB`TzO9&F"
            "4Sp!Xp1apS1r}*?}gk^5^qU`%m=-Xu_6HCV4*jS8s?Wto~$@zs*1YXK2F9pMO4S^U4320*WZ"
            ">f0cQj_MbfeAqlgrT^VxncJ8(#lRQ<9AOb1s+qP}DZ`*FWo!hB01uo2W>+aTTZ}YCb&3*Rm$"
            "PYx=-Ok;5Jr}5U+wJITA$VvpT?L7ifrMkX?#_TKSIu2}8?5>|NOC3IB{z6?=jMUU$=!B$+wB"
            "0j2Aj9L&2E=&d%GSeXZCg{1Jk){V85>g3E0lv`i6mlcU#`=+-k7X)hDe5I)OWH)gBO+-|Pn1"
            "46ogx6(D-*$*2QJL9(0c8<^HUv>onl0O5p>`v"),
    "GRAS": (13, 9, "00d26a0084631c1c1c",
            "c-muN3(jF++~ld*z%$8H)qrslj0GlACV8qX0~4MqlRQ-b6Rr&+"),
    "GRAS_2X": (26, 18, "00d26a0084631c1c1c",
            "c-muNVBp<$JAnZVQYLx%z*wH14Il=y$|O%s0}x9R$Wm2<v%q2}H70q1#n?Q7ER`h(Agn-@Ni"
            "!H2j679^fUL<tRv?%)gMo2UCy2FZGL)q%6wJT_VgXT50?!nnj!vLK2`Mm^4}#?hv=xjz02>)"
            "9?E"),
    "IGUANODON_SPRITE": (102, 50, "767549706d448b896461643f505337393d24b2b08d",
            "c-pO$Pe>F|9LHx{HCEYRr_ECE;PMt`aYYH{REfwey|+d+LkCU7b;*N&wyqsIc#v>bLFe_@f="
            "<OiNeY{+vxh)DW*vf9Vsj5kM?;VfUFy(pCf7eXubo4~FwC3zyx;ft@BIYfKV4@^3)3F3zLm{"
            "<ZOUh|#B~o?ONeT<v2z`1t+zH7=os}9C<%MY2U_$(or>nYU;$~*3l{f=MaH~|c5w>o|53Sj_"
            "^bUY2Meyg>nv_mOQqg$#ZLbm7xidl<kvnHxa_L<oghXeHrTc9tn20;xM6LDtYTvXTV<yPM#@"
            "ccEKD)e38J_#Hw86_JaRL32}~(e2NG_@5@O;9*LFbg*AXR1mnf0wh}-GVl%+<nlSFVEBy13L"
            "-vzsv1&oAs6&ae%7<jep()KK?yb=|bon^WjHY940^BXSKOfAtLQD}086162DQ61$@Vt!<r+A"
            "zY5fqN<mNX&@!oRn-OBx>#6Az=o2QxhQwVeDkHHEW5%PQWmm$EHpa?IfH%=%S|TONb?t!@WY"
            "&1fsVwBQXpi5LC4x;(f;wh!t(=HOxNVgwzcH_WrP-nRffx@R`K!I#J1(eO)x?X+^|z;E3m$r"
            "EZ~(nzZs~tBh%Sk<I5SA^h}cM>edMj3|i~_XXlg&dfz_S>M#oo#Tz$KShVCUic>P<G4joaVU"
            "LdXW)1)Wb0sGFip;8tjgM(;6!}#0{6fTH{x}9Yj*|APEGdnD6yRF+LNu#ULiQT9ekGJU|VmY"
            "w`D^Fbu}f#d6*@YA;U&DU@-maO&-<<!7dvRQE(iVvmETTSjBvkurxT6;bq>&W}O6X!)fMVd3"
            "%J)GtNl{|Cc$U1$(>fxKwwIKh8=vR-d<@K824J@&`8kDL(e;#TPp*Jx>7p#|&*Pje@1-=L<D"
            "vZDtyJ*q?d$*XQ40UE^T"),
    "MAMMUT_SPRITE": (97, 69, "69472eae9d8d6544243c26194d3222643c255a3d27",
            "c-n>5K}_3L7yw`=O;=!>x`EVbQV(6_luaV7)I+yZse0mJ(Hy7DD%rt6rN!k?f!Z+|j;pjz>^"
            "C!-3hNHLOj<5xJRcUIhaF~0+np-RTaybznr16&C}wREy!UJ;BqdM_IT8N!zu*7+{W~1Ddqid"
            "mS?(1_n1^ep|9Ayz<sosp_Z0|9Ag=v>u!*46>F*bf3kRo!OdVt6#KA~3bsZag81V-nVFe19q"
            "$bs;`>S@ugN=zi4T1!p?t|#HS(&1FO^o3u`=Q)w!Cpf0)DtXQ`NfHSkclgq=dpQ$<t%Y_nj$"
            "s#0B>b}jgAo<#o~2xuZd|<3hOZbqcSkGgLn<`mFG<mUy5cyUYHxmQ-o0p<nkU9>O||`Vq5Qy"
            "6<vHLMNDktJqw0T8CF)$=!qCEI>Tj(T*uhcC!J=@nzNUTo7-o}RZCn|N!sjs8AbmQepBql`="
            "|`0Q>8f(iAXOs>f7?-eMza{vGfX%Q#%atc^Up~K)2+LODhzSaT7a3%i;}sPRr2KkT-fXm@^C"
            "W4v}eB4ShlrcWzcHfEw<Qq1BS^7%__E7YsRNS3~dnmnTBB8AG?u3|>mD<sBr`%h3{9Rr7k*z"
            "^30?k%?B;u_&qu>Bmp7k)|nkmW&i6vm3@kBKg}ff!N1)Q4Kkp3my_F>Vo7tHm(xM>v^7I=nY"
            "Zc$m{N38X7Y(87vV~tz<R`De*tB+v2&N3HB5W4?b8bNx+cvxl0qTxE3)>{EUaftQL{}A@}PY"
            "!u#mFeaBSCyDf5~!~@%o6CMhiJLLXNlLvv-`kY43Bi(d!maIC|zU?Z*qZGvrhS;|BGj!L23p"
            "LcS@Y6|I`;yZhiqG)oxfe(Vu{&#|lqzC(*CBtv%QQ0d=C^b_x+c=hSmOG+hv;Md7RQObi2sT"
            "$ySz1zozZ2%#M>0zps0tT3HIz?1b+gAbA4IJIcqehyiRjcY^|4-fL;dgTti8Xp`;Fti2n6>{"
            "dEYBXCdyPcveNcQqh*#wgl*$-#J(=!?s4AGPFVIWz8$2k8Wds#4TjZIU598cUQOA4niCIcN;"
            "?;h4X%Q9hc3yb-FoZ(+-djOx;QD=<`v3jJ)$VOI93qU0W}E%ZYUZ^RbUQK4Vo*utBB&=^<ek"
            "B_01u$JojeU2cG(oN=9^qq{R@q!^%*NhI%HB=w<}(=Oshv|w`P2nnj9#_urndd;+rXnsy7g&"
            "`X09>-jc<y40vTfYR67*f5KrKpRc+B+gVGF6?yt|58f4@1)MB3-GWZ6Ae>i;h9-<{?2~IkjG"
            "|t(OcU&GZ)$@23Z--&D6CUf7Fh^#XJjr9Yx|x;R`zi6C+HGE|X+hW~?p9I|Vp=iMsm12I6a8"
            "L=!RFxOH;aUZqNNTn_x9We)%AfeR_v3WnIBXU_GL8P$AtLk<Gnhekvke329CV}eIqgg-FVSQ"
            "Y21H=h7Kz|bynX?r|nh83BqK2Gq`-w-e44YC=vqL`vq;cI~?ekwZ5zB^aHI#v4g}O-Go6r1D"
            "s{-*V;^dc5Yw+UI`XFAZqRVhhu1D_$6^D4SXFNdRIJ7sQP_>`>if93XLOs&jQ}yUbP@7|08p"
            "=W~(yRqd-m)iiny{c%k#aXR)eI#*ET)ToTeqjbxtp47`rD@kHUso=W~Mo!hwExSN?Ow;uiyU"
            "%SzX(h"),
    "PACHYRHINO_SPRITE": (82, 38, "8576577b6b536f61499b91765a4e3c7c745544392c",
            "c-muNAPiW18}Lah<}Sb^%i*QE1&_3Q)=_f@oU%;zf!ZdxEoX}AE_-x<fq`?vBu`bH|LD#T42"
            "l1L<p2YxkgCcgl{vFd-a?b!^Z)zz8B8v>-PPWDtKH4anTjIaDW1FSTRh9MPL)ToIg7k<g^K)"
            "<T*A_7cDw9a=}#k1l}X+!CV8q0d0MJLr5qR-6*ITZ^4;S7J;zU7$$Q76GS{S;DsyIlWEs^G7"
            "(AkLx7<!oDcqV<c3i1AJ*g;l)9h^FNp%ejYC`WBm_)9fzvksK>E@P6K*NCyuheUsd^dTX6uF"
            "{qUBMvm#4qgHMwMq%*9&>7Jo54v^3MA8Hgm}&mC4(}{xL8J=M?8|yLQ~<ZMsg`QKd5fq~g5)"
            "x!Z5&<_g{24s?H~j92D1KUMQ=caYP{G9DHC{r~^J!G7EI{||t!n<@+R?xe`ofhr)oJu@c7YW"
            ")X=tK7B&Ajfyi-F9Tz?c9AIRUSc{7JdHze?*{Is&+-Iy<KV76`fP2sykafDJuMb1w#7lu1lW"
            "Qxm$O2<pN#)c(%%<sPKPC0iGasciXjVdAB=N7Xb~wtukp=`3L04eiP(r;%BMinX6QGblX*zN"
            "At>&QwF1uXQcTwl|^1*OE%|SneVPU88z84O4T=Jc`Fs2zjZrzd%b&-_a2Po#QrtOQ|*85w%h"
            "-gObXtECA~><TKxxsCy!#WrD;a4TR_SC|DP<1#ipA<?dJdbKRj>WOp4u)Elsl=ja&PLQFzOw"
            "(0w?hWA`v}l}!rXhBZg1MgeVAEWZ@I9k(>gxj)4?q_4{Yz0~*1uLPScv))hHKS1ff!dN}V68"
            ">WS0|u7!KSKXtEg(t{y$AZfeDmA~*rfSNj{v0=!&ii&NCN;XT^m9"),
    "PTERA_SPRITE": (73, 24, "8f765e8168536a5245a691762b1d17c5b79d524036",
            "c-mc&JxD@P6vyw&3`G>N4~Hn!F4+=<NNWzSco*IjZVoy~)NrFAS{ii7K?u^Ti!~S`MQh00N@"
            "){X`k=u#*ytiONf3IvPw~B{XSnCU@1FlT_kR)6V<s_7^)#{-0Mf`5PRB4=J54_fRH~@oM%Q9"
            "PORNq6RLNtO)6rb!grD{xsI+#C8DVZi&>z)$<DjV2LvU$5q9cz~=IWLpS8GX(gow}B<FE+)%"
            ");MrlAJS^bUr@ZcMuZdgBHa^EMWsJQ-9a{%UP<Y35rc!P~a2f4F-H(S$X3dhNLmF&?=j^lch"
            "HNpev2ZOc&$^;HH<mKmi;zzDUw|vxVAO1Oc?E0;yVQf}tuI+4!U|f^T*M$qAFSuyyOb7Opa>"
            "BKxM92;6(Anw2VKx=(oKyQoJ2g72DJQ*7nzoz%IRSzJ{2v|lkX*LL>e1^U`26uLPfv0yX7)k"
            "{X!V9@R>AEj_!2sBJ=_LaX9opTRj#|NJoabjY0eAC)fPWQuZGjkbb>}v<in#f|RH*ZJzA7)g"
            "f69"),
    "RAPTOR_SPRITE": (50, 27, "baaf97e7e4d37867535a48388f7d66a18f74ab9a7e",
            "c-muNKn83#8W_+3dwHG*nviwX&Q3I;;``ZU4^V}&uV=kZKoMbld+h?c@ppfri!iSH17}PB|N"
            "rOzNd|`ZPhcYE_jAAPkKV7s2)B;;Z|>dA)o=Ix>E5pZ75bgsyY0^O|3L850c7IqZTAg;w954"
            "V+yBR(2dQGZbvp;FwEyqBU+=Q-0KF}@?JdN)eE<Lby8E>nC?vG)0Mt$IPp{qHxfD5Ym~8({F"
            "#Cw&aweN-28MsAp1D7lfk6*NXxg72Xg+4y^SlF1i21}G2Q(oy?+55XCFlA9T}ajoLlv|3K6D"
            "|L6fc<Z08Z;(fd"),
    "SPINO_SPRITE": (90, 45, "464c4982857d60645f3e42422e3434545a564c5450",
            "c-muNAQ5B`QZU<3r2(HjWBShH`V$=Rsd)eY{`=Y3RIp9*oCTuY|NlJx|9=jq0?Fm-)%hAg#{"
            "KyxkG%i?6T^VpzAs~}YjPPFnCwrgOgQ}izXF=wYPYLxId8sy!oXnm%rkYG=l?%XP*rfg`Pe4"
            ">xpGd*0tU%xH&Z6vPHFjuszTt9m#3=dlY2Q+7*i%Wd8&D;PWX!&B#h65Jh!Dxs#lzJBT;4k8"
            "G}hFo95p@bE$Ox|Nr+-@~KIFoN%_s;8EhF69uR$%)bBgRGAb}eEZG4+qK_SH+iag^P#GUOW6"
            "YS=;dwJxxatU-FEYhr<x>Mm~ke6Nat<pc78{u_vb&KePoi)0xSW~|Lwn>-~H$Nj?CS7Pm*T}"
            "wn+PZK7BJ#Ma{R5Zzg{<x`0KA&W$twj=$}^ZSw7Q?l-kEY*D|w=3(yJdACis*~@)Do^u<EiV"
            "b`Ioc;4LUwzx{xt-^eZ(~uyHs{OC=i6?ppSzutVx7B9ea}O575C13Y~MbwcH6)EcB$%Vzi-?"
            "29Yc*D=CsD|8|Kb`x_9&O&$=7te!l(o<ZUx#1uXXr7`|+oRB5>9cK)Q?NlyO%|9v|@=Kw+hu"
            "X)b`_N5G*DHE4(zUQnUb~|_52~X=<q)5(usllL^!N8m|VcG5K$>3z@tvji9HbRBx1qQ|<V8}"
            "k*w&nBrVjYOZn<Bp@z*UGfFmQq_{WI;_?A%8wP|;{Ulvw5i`Ay#FmUML<EN&SS&mgPd0ujQ;"
            "BAER1|G?r_)e<>KIzjQtRDGL)^X<=RPzjb+WEB$NaI5wP=AiFJ0Z_pyn8_d)m?v2--#HD<-e"
            "P$eDmZ64fJ{1R0pT*8!LEXV^D`{(dK^Gk!7UAvW3<bK@|g<IRro>*7`0TGfFgRjuQ&mw)Sto"
            "xSkcNgrb`febrNuuWP*^eVzj|oYHoqp%9xB@n)%(^Cm<D!yXz&e7n$<+A8UY9eff`bBo*WUC"
            "s8Tt"),
    "STEGO_SPRITE": (88, 36, "6161553e463c4e52479889756d6c5e847969535d50",
            "c-obdUr19?9LLYbGzNocMG3t~U8T?|D_BsW_o+PFj)6$UQi(BScka|fHPC|g5+uFkaTwg83%"
            "augNs!yM5Y2}k5*?!{W4jl{hmlF%7ZW2>*J%~@=U$`pa9+M2&hPvC{(c95|2Pl-q3>GQSr3*"
            "p?5H0I)?!ey18@gaaiAWUG=XG!6{mBsO&W5W!NOE=$L($Nch!42Uy7Ly$aFP?1{77Gxs<C&!"
            "Md)N)o#Ze`<Gn8Hji^PNF+#%q*^j#Wq;@<E8E<|eY|m1<P;HAhWdqV>AL})GyZ_-{Q{3c`p&"
            "Dq&84?LtC-%?YyawQ7|1bUED*dw&SBDNktcot!{5j=tLyM4u9I+eFXB!lPlx4v`bE)(!Ndb_"
            "E%`J)b?d|Al~5S2r(q4JtfyN(C5IldZ!DYd7Jz<VjvHC>W{7i(Kx$*f4$YT5@yU9AMj?&aAS"
            "mm5S;(Z82WB>U<=c_Zg)O)|CrX(fWu-GOC&~es-hz(@9L`7~UnnfD^;iTX!%EqY#t!3AUzYm"
            "7!vSGU@y`>FNEXGh_(*_P5{x2dWbt*Vm_ZiE9f4<lSG$z9k^Y$r!mI?35IEWaE!$BVBosRZU"
            "1xD4j|ZcKhOmbrzfHu9Y%-TP3FAB(jNVt9CS>GRCQSiHLI|n>MnOI(rjbX&LyYP^7;O?Y=Ds"
            "eqLiLr?*=EHYL#BDGvHLn^R?LDXL^OfQ=<_UqF@n5WKsE0IMynfjYXLT&3+O7!;gAMkJ!JP%"
            ";0cUfR&TRbZ>QN-RKpmn4%{>Q=m=;D4G+$Xd+Dz<9(5!2p!Dq%{5S=|`r?xOdcFc}YW!F"),
    "STRAUCH_GROSS": (19, 12, "00d26a0084631c1c1c",
            "c-muNkW`s8gMop8?WD@2U<L-pO`a-~yb>6ACIM+rA1JNakOHPv8F0}VP?}fB(`5=!J>!x|nQ"
            "D`K7y#)y8zu"),
    "STRAUCH_GROSS_2X": (38, 24, "00d26a0084631c1c1c",
            "c-muNU|?YLRGH+dvWx)=jKJI}2OvDgNnq}z8DJiB4wM@V=H666=0eN?A+H>`IbfvO05=DOR1"
            "HwLK&yF>xl<0Ha3?jSP>-8|%0;t?R|tj6xCq5n3??XUW?<`tuwB4DVqm!B0^&}}R0;BI0CJ@"
            ">LDIK*x6RIBU;qGP3v0g"),
    "STRAUCH_KLEIN": (13, 9, "00d26a0084631c1c1c",
            "c-mty^VDo$oaCu$z%$8HWmyW4n4$tATtEbvn*kztfr4rPK_m{e"),
    "STRAUCH_KLEIN_2X": (26, 18, "00d26a0084631c1c1c",
            "c-muNU{0Cjsj`d#2qaa2tSJY8tdk(tq!|nhW}Z+M<0J?xn1Kh%@=8d7vOIm@EDaUBEEhN{1q"
            "&+!&f*n<nasGvQ&nY>$E2VH2D3??+ivHo%w_-p{u4M;"),
    "TANNE_GROSS": (15, 28, "00d26a0084631c1c1c",
            "c-muNkV;?xf|EWV@*<eLl>;Q$JT)8OWG9$B=?f%{JXH-~qzRZb^VHnHz&OcMWf_cI1R^17AR"
            ";_Ka>@Z-ArOfyk^&?r&By?g$ReI96FpTX<Zio_yX^)8*o6Q94=l6"),
    "TANNE_GROSS_2X": (30, 56, "00d26a0084631c1c1c",
            "c-muN0D@Bq3~+$NX7ltR$Tpee*#H;6odXv)^3;ThGfwhUH6Ve_tKzAt1{2@r>AL~S=9%QFvJ"
            "4A51<0Oq056-_Q^-?g$qa~iF3>JBsJIGH&7>I^Y)LRX7%yAO1;m~VW=n(Zx(#NZ1gr5%z{6("
            "q1hc`xh{B!-Q3Gb*gxHk>4orv|P>>SAW}F0N1A~-tNhgHu2@GB{s2g(8)F82WU~FLU;$rhE!"
            "PKiU@NR<HyA2%R5H#fgE;g9z1d|Q9+ivG>I|U{Wpr<{COAs~y!@H1j"),
    "TANNE_KLEIN": (11, 18, "00d26a0084631c1c1c",
            "c-muNo58@qU=$1_OhAO$Yz79#NnQ!)1kWT-A9NyRlBZ?^g2+?}@@(MUHamxb0c0ouVQ&@$"),
    "TANNE_KLEIN_2X": (22, 36, "00d26a0084631c1c1c",
            "c-muNVBlHC00D4D%9I0Wj7$|MBX=8w!K^ZA1}Z~RWl}IIL&{~+WH3WIWy)<Z<D|+YuLP_NHc"
            "ypFo<1PPM4$+maT91x4v=94lG1Fz$6#CnW*9Iqn1L9+K#@rxhN=OA!2@QfEJHAOmB3PJ47{7"
            "b+P5*JK%}M|z+?a^k10S_L+-ZQIm>QC!hu%}<Ocu;P)w="),
}


class _Sprite(tuple):
    """Bytes-Zeilen mit Palettenindizes und zugehoeriger RGBA-Palette."""

    def __new__(cls, rows, palette):
        self = super().__new__(cls, rows)
        self.palette = palette       # Index 0 ist transparent
        return self


def _sprite(name):
    """3-Bit-Sprite entpacken -> _Sprite mit eigener Farbpalette."""
    w, h, pal, blob = _PACKED[name]
    if w <= 0 or h <= 0:
        raise ValueError(f"Ungueltige Sprite-Groesse: {name}")
    rgb = bytes.fromhex(pal)
    if len(rgb) % 3 or len(rgb) // 3 > 7:
        raise ValueError(f"Ungueltige Sprite-Palette: {name}")
    palette = ((0, 0, 0, 0),) + tuple(
        tuple(rgb[i:i + 3]) + (255,) for i in range(0, len(rgb), 3))

    raw = zlib.decompress(base64.b85decode(blob))
    stride = (w * 3 + 7) // 8
    if len(raw) != h * stride:
        raise ValueError(f"Ungueltige Sprite-Datenlaenge: {name}")
    rows = []
    for y in range(h):
        value = int.from_bytes(raw[y * stride:(y + 1) * stride], "big")
        row = bytes((value >> (stride * 8 - 3 * (x + 1))) & 7
                    for x in range(w))
        if any(v >= len(palette) for v in row):
            raise ValueError(f"Palette zu klein fuer Sprite: {name}")
        rows.append(row)
    return _Sprite(tuple(rows), palette)


# ---------------------------------------------------------
# Dino-Sprites fuer die Kopfzeilen-Animation, je eine Phase, aus der
# Asset-Extraktion (assets/extracted/, gepackt mit tools/pack_dino_assets.py):
# Theropode 90 x 45, Iguanodon 102 x 50, Brontosaurus 153 x 79, Mammut 97 x 69,
# Pachyrhino 82 x 38, Stego 88 x 36, Raptor 50 x 27, Carbonemys 59 x 26,
# Dimetrodon 61 x 26, Ptera 73 x 31 (Anzeige-Skalierung pro Dino, siehe DINO_RUNNERS)
# ---------------------------------------------------------
SPINO_SPRITE = _sprite("SPINO_SPRITE")   # Spinosaurus, schaut nach links
RAPTOR_SPRITE = _sprite("RAPTOR_SPRITE")   # Raptor, schaut nach rechts
PACHYRHINO_SPRITE = _sprite("PACHYRHINO_SPRITE")   # Pachyrhinosaurus, schaut nach links
STEGO_SPRITE = _sprite("STEGO_SPRITE")   # Stegosaurus, schaut nach links
CARBONEMYS_SPRITE = _sprite("CARBONEMYS_SPRITE")   # Carbonemys, schaut nach links
DIMETRODON_SPRITE = _sprite("DIMETRODON_SPRITE")   # Dimetrodon, schaut nach links
IGUANODON_SPRITE = _sprite("IGUANODON_SPRITE")   # Iguanodon, schaut nach rechts
BRONTOSAURUS_SPRITE = _sprite("BRONTOSAURUS_SPRITE")   # Brontosaurus, schaut nach rechts
MAMMUT_SPRITE = _sprite("MAMMUT_SPRITE")   # Mammut, schaut nach links
PTERA_SPRITE = _sprite("PTERA_SPRITE")   # Pteranodon, schaut nach links


# Anzeige-Overrides fuer klassische Shapes mit der Basis-Palette.
# Abweichende eigene Shape-Paletten bleiben vollstaendig unveraendert.
DINO_COLORS = ((0, 0, 0, 0), (0, 210, 106, 255), (0, 132, 99, 255),
               (28, 28, 28, 255))
# Hintergrund (Berge): gleiche Indizes, aber gedaempft, damit die Dinos
# davor stehen und nicht mit der Landschaft verschmelzen.
BERG_COLORS = ((0, 0, 0, 0), (0, 118, 60, 255), (0, 74, 56, 255),
               (14, 20, 18, 255))
# Mittelgrund (Baeume/Straeucher): zwischen Bergen und Dinos
TREE_COLORS = ((0, 0, 0, 0), (0, 172, 88, 255), (0, 106, 78, 255),
               (22, 28, 26, 255))


def _lerp_px(a, b, t):
    """Farbe b mit Anteil t ueber a - ohne dunklen Rand an Transparenz."""
    if a[3] == 0 and b[3] == 0:
        return (0, 0, 0, 0)
    if a[3] == 0:
        return (b[0], b[1], b[2], round(b[3] * (1 - t)))
    if b[3] == 0:
        return (a[0], a[1], a[2], round(a[3] * (1 - t)))
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(4))


def _shift_columns(px, frac):
    """Pixelmatrix horizontal um frac (0 < frac < 1) nach links schieben."""
    if frac <= 0:
        return px
    w = len(px[0])
    out = []
    for row in px:
        out.append([_lerp_px(row[x], row[x + 1] if x + 1 < w else row[x], frac)
                    for x in range(w)])
    return out


def _palette_for(rows, colors=None):
    """Nur klassische Basis-Shapes mit Ebenenfarben ueberschreiben."""
    own = getattr(rows, "palette", DINO_COLORS)
    if colors is None or own != DINO_COLORS:
        return own
    size = max(len(own), len(colors))
    return tuple(colors[i] if i < len(colors) else
                 own[i] if i < len(own) else (0, 0, 0, 0)
                 for i in range(size))


def _flip_sprite(rows):
    """Sprite horizontal spiegeln und dabei seine Palette mitnehmen."""
    flipped = tuple(row[::-1] for row in rows)
    if hasattr(rows, "palette"):
        return _Sprite(flipped, rows.palette)
    return flipped


def _foot_groups(sprite, leg_top):
    """Bein-Gruppen: zusammenhängende Spalten mit Bodenkontakt (Lücke ≤ 2)."""
    h, w = len(sprite), len(sprite[0])
    foot_cols = []
    for x in range(w):
        bot = max((y for y in range(leg_top, h) if sprite[y][x]), default=None)
        if bot is not None and bot >= h - 3:
            foot_cols.append(x)
    groups = []
    for x in foot_cols:
        if groups and x - groups[-1][-1] <= 2:
            groups[-1].append(x)
        else:
            groups.append([x])
    return groups


def _walk_phases(sprite, faces, fly=0):
    """Zwei Bewegungs-Phasen aus einer Einzelzeichnung synthetisieren.

    Land-Dinos: die Beine (Fuss-Kontakt-Gruppen in der unteren Zone)
    wechseln GEGENPHASIG ihre Scherung (bis 2px nach vorn/hinten,
    am Körperansatz ohne Sprung) - das gibt das klassische Trab-Bild.
    Fliegende: der Flügel (alles rechts der Schulter) schwingt als
    Ganzes ±11 Grad um das Schultergelenk - linearer Versatz, an der
    Spitze also rund 10 px; der Kopf bleibt ruhig.  Damit nichts
    abgeschnitten wird, bekommen beide Phasen oben und unten Platz
    (pad); die Füße bleiben die unterste belegte Zeile (ihr Versatz
    ist dort null).
    Beide Phasen behalten die Palette.
    """
    h, w = len(sprite), len(sprite[0])
    palette = getattr(sprite, "palette", None)

    def finish(phases):
        if palette is not None:
            return tuple(_Sprite(p, palette) for p in phases)
        return tuple(phases)

    if fly:
        root_x = round(w * 0.23)                 # Schultergelenk
        amp = round(math.sin(math.radians(11)) * (w - 1 - root_x))
        pad = amp
        phases = []
        for sign in (-1, 1):                     # -1: Aufschlag, +1: Abschlag
            rows = []
            for y_m in range(h + 2 * pad):
                row = bytearray(w)
                for x in range(w):
                    dy = (round(sign * amp * (x - root_x)
                                / max(1, w - 1 - root_x))
                          if x >= root_x else 0)
                    y_s = y_m - pad - dy
                    if 0 <= y_s < h:
                        row[x] = sprite[y_s][x]
                rows.append(bytes(row))
            phases.append(tuple(rows))
        return finish(phases)

    leg_top = h - max(4, round(h * 0.24))
    span = max(1, h - 1 - leg_top)
    groups = _foot_groups(sprite, leg_top)
    if len(groups) < 2 and groups:
        cols = [x for g in groups for x in g]
        mid = (cols[0] + cols[-1]) // 2
        groups = [[x for x in cols if x <= mid], [x for x in cols if x > mid]]
        groups = [g for g in groups if g]
    if len(groups) < 2:
        return finish((sprite, sprite))   # kein erkennbares Beinpaar
    phases = []
    for phase in (1, -1):
        out_rows = []
        for y in range(h):
            row = bytearray(sprite[y])
            if y >= leg_top:
                k = (y - leg_top) / span
                for gi, group in enumerate(groups):
                    sign = phase * (1 if gi % 2 == 0 else -1)
                    shift = round(sign * 3 * k)
                    if shift:
                        for x in group:
                            row[x] = 0
                        for x in group:
                            nx = x + shift
                            if 0 <= nx < w:
                                row[nx] = sprite[y][x]
            out_rows.append(bytes(row))
        phases.append(tuple(out_rows))
    return finish(phases)


def _scale_pixels(px, factor):
    """RGBA-Matrix ganzzahlig vergroessern (Nearest Neighbour)."""
    if factor <= 1:
        return px
    out = []
    for row in px:
        big = [pixel for pixel in row for _ in range(factor)]
        out.extend(big.copy() for _ in range(factor))
    return out


def _scale_sprite(rows, factor):
    """Index-Sprite per Nearest Neighbour skalieren (auch nicht-ganzzahlig).

    Die unterste Zeile (Fuesse) bleibt immer die unterste Quellzeile,
    damit alle Fuesse bodenbuendig bleiben.  Die Palette wird mitgenommen.
    """
    h, w = len(rows), len(rows[0])
    nh, nw = max(1, round(h * factor)), max(1, round(w * factor))
    scaled = [bytes(rows[min(h - 1, y * h // nh)][min(w - 1, x * w // nw)]
                    for x in range(nw)) for y in range(nh)]
    if hasattr(rows, "palette"):
        return _Sprite(tuple(scaled), rows.palette)
    return scaled


def _sprite_png(rows, colors=None):
    """Palettenindex-Sprite -> PNG-Bytes (ein Index = ein Pixel)."""
    palette = _palette_for(rows, colors)
    return _png_pixels([[palette[v] if v < len(palette) else (0, 0, 0, 0)
                         for v in row] for row in rows])


def _dino_spec(name, sprite, faces, speed, frame_ms, zoom=1.25, fly=0):
    """Einen Dino für die Animation beschreiben (eine Phase).

    `zoom` skaliert die Zeichnung pro Dino (Nearest Neighbour, unterste
    Zeile = Fuesse bleibt erhalten); die Groessenverhaeltnisse folgen der
    Jurassic-Szene-Vorlage (Langhals : Theropode = 2,7 : 1), deshalb
    laeuft der Theropode mit 0,8 statt 1,25.
    """
    phase0 = _walk_phases(sprite, faces, fly)[0]
    return {
        "name": name,
        "frames": (sprite,),     # eine Phase (kein Phasenwechsel)
        "faces": faces,          # Blickrichtung der Zeichnung: "left"/"right"
        "speed": speed,          # Pixel pro Sekunde
        "frame_ms": frame_ms,
        "fly": fly,              # > 0: Flughoehe ueber der Grundlinie in Pixel
        "zoom": zoom,
        "w": round(len(phase0[0]) * zoom),
        "h": round(len(phase0) * zoom),
        "foot": round(max(i for i, r in enumerate(phase0) if any(r)) * zoom),
    }


# Reihenfolge = Tempo (langsam -> schnell); Groessenverhaeltnis wie in der
# Jurassic-Szene-Vorlage: Langhals : Theropode = 2,7 : 1 (Theropode 0,8).
# Zwei Phasen je Dino, aus der Einzelzeichnung synthetisiert (Lauf: Beine
# geschert, Flug: Flügel schwingt ±11 Grad um die Schulter); frame_ms
# = Dauer einer Phase.
DINO_RUNNERS = (
    _dino_spec("Brontosaurus", BRONTOSAURUS_SPRITE, "right", speed=9, frame_ms=550),
    _dino_spec("Mammut", MAMMUT_SPRITE, "left", speed=10, frame_ms=550, zoom=1.0),
    _dino_spec("Iguanodon", IGUANODON_SPRITE, "right", speed=11, frame_ms=550),
    _dino_spec("Carbonemys", CARBONEMYS_SPRITE, "left", speed=11, frame_ms=550),
    _dino_spec("Stegosaurus", STEGO_SPRITE, "left", speed=12, frame_ms=500),
    _dino_spec("Dimetrodon", DIMETRODON_SPRITE, "left", speed=12, frame_ms=500),
    _dino_spec("Pachyrhinosaurus", PACHYRHINO_SPRITE, "left", speed=13, frame_ms=500),
    _dino_spec("Spinosaurus", SPINO_SPRITE, "left", speed=16, frame_ms=450, zoom=0.8),
    _dino_spec("Raptor", RAPTOR_SPRITE, "right", speed=22, frame_ms=400),
    _dino_spec("Pteranodon", PTERA_SPRITE, "left", speed=40, frame_ms=350,
               fly="canopy"),
)
DINO_H = max(spec["h"] for spec in DINO_RUNNERS)


# ---------------------------------------------------------
# Side-Scroller-Hintergrund: Berge (Unterkante = Grundlinie)
# ---------------------------------------------------------
BERG1_SPRITE = _sprite("BERG1_SPRITE")   # Bergkette 1
BERG2_SPRITE = _sprite("BERG2_SPRITE")   # Bergkette 2
BERG3_SPRITE = _sprite("BERG3_SPRITE")   # Bergkette 3
BERG4_SPRITE = _sprite("BERG4_SPRITE")   # Felswand

BERG_PANORAMA = (BERG1_SPRITE, BERG2_SPRITE, BERG3_SPRITE, BERG4_SPRITE)

# ---------------------------------------------------------
# Baeume 1x (Reserve fuer einen Vordergrund, Unterkante = Standlinie)
# ---------------------------------------------------------
TANNE_GROSS = _sprite("TANNE_GROSS")   # Tanne, gross
TANNE_KLEIN = _sprite("TANNE_KLEIN")   # Tanne, klein
BAUM_GROSS = _sprite("BAUM_GROSS")   # Laubbaum
STRAUCH_GROSS = _sprite("STRAUCH_GROSS")   # Strauch, gross
STRAUCH_KLEIN = _sprite("STRAUCH_KLEIN")   # Strauch, klein
GRAS = _sprite("GRAS")   # Grasbueschel

# ---------------------------------------------------------
# Baeume 2x (Mittelgrund, eigene Entwuerfe)
# ---------------------------------------------------------
TANNE_GROSS_2X = _sprite("TANNE_GROSS_2X")   # Tanne, gross (2x)
TANNE_KLEIN_2X = _sprite("TANNE_KLEIN_2X")   # Tanne, klein (2x)
BAUM_GROSS_2X = _sprite("BAUM_GROSS_2X")   # Laubbaum (2x)
STRAUCH_GROSS_2X = _sprite("STRAUCH_GROSS_2X")   # Strauch, gross (2x)
STRAUCH_KLEIN_2X = _sprite("STRAUCH_KLEIN_2X")   # Strauch, klein (2x)
GRAS_2X = _sprite("GRAS_2X")   # Grasbueschel (2x)

# ---------------------------------------------------------
# Vegetationsreihen.  Die Zusammenstellung wird bei jedem Start
# zufaellig gewuerfelt (Vorlagen, Reihenfolge und Abstaende);
# Formen duerfen ueber das Kachelende hinausragen und werden dort
# umgebrochen, damit die Kachel nahtlos bleibt.
# ---------------------------------------------------------
TREE_BAND_W = 720        # Kachelbreite der vorderen Reihe
TREE_LIFT = 12           # Standlinie: so viele Pixel ueber der Dino-Grundlinie
TREE_SPEED = 5.8         # px/s

# Hintere Reihe (zwischen Bergen und vorderer Reihe)
TREE_BACK_W = 640
TREE_BACK_LIFT = 24
TREE_BACK_SPEED = 4.8
TREE_BACK_COLORS = ((0, 0, 0, 0), (0, 138, 70, 255), (0, 84, 62, 255),
                    (17, 23, 21, 255))

# Vordergrund (2x-Formen, vor den Dinos auf der Grundlinie)
TREE_FRONT_W = 560
TREE_FRONT_LIFT = 0
TREE_FRONT_SPEED = 11.0


def _make_band(choices, width, gap):
    """Reihe zufaellig zusammenstellen: (Sprite, x) fuer eine Kachel.

    `choices` ist eine Folge von (Sprite, Gewicht); `gap` der Bereich der
    Abstaende zwischen zwei Formen (Pixel).
    """
    sprites = [sprite for sprite, _ in choices]
    weights = [weight for _, weight in choices]
    band, x = [], 0
    while True:
        sprite = random.choices(sprites, weights)[0]
        band.append((sprite, x))
        x += len(sprite[0]) + random.randint(*gap)
        if x >= width:
            return tuple(band)


TREE_BAND = _make_band(
    ((TANNE_GROSS_2X, 1), (TANNE_KLEIN_2X, 3), (BAUM_GROSS_2X, 1),
     (STRAUCH_GROSS_2X, 4), (STRAUCH_KLEIN_2X, 4), (GRAS_2X, 3)),
    TREE_BAND_W, (6, 20))

TREE_BACK_BAND = _make_band(
    ((TANNE_KLEIN_2X, 3), (STRAUCH_GROSS_2X, 3), (STRAUCH_KLEIN_2X, 4),
     (GRAS_2X, 4)),
    TREE_BACK_W, (8, 24))

TREE_FRONT_BAND = _make_band(
    ((GRAS_2X, 4), (STRAUCH_KLEIN_2X, 4), (STRAUCH_GROSS_2X, 3),
     (TANNE_KLEIN_2X, 1)),
    TREE_FRONT_W, (30, 80))

TREE_FRONT_H = max(len(sprite) for sprite, _ in TREE_FRONT_BAND)
TREE_BACK_H = max(len(sprite) for sprite, _ in TREE_BACK_BAND)

BG_SCALE = 2             # Berge 2x vergroessern (ganzzahlig, Pixelart)
BERG_H = max(len(part) for part in BERG_PANORAMA) * BG_SCALE
TREE_H = max(len(sprite) for sprite, _ in TREE_BAND)
BG_GAP = 23              # Bergfuss ueber der Dino-Grundlinie (halber Abstand)
# Platz ueber der Grundlinie: Berge oder Vegetationsreihen - was am hoechsten ist
SCENE_H = max(DINO_H, TREE_LIFT + TREE_H, TREE_BACK_LIFT + TREE_BACK_H,
              TREE_FRONT_LIFT + TREE_FRONT_H, BG_GAP + BERG_H)

# ---------------------------------------------------------
# Versuchsaufbau: Landschaftsbild statt Bergen/Vegetation.  Die Kachel
# wird per Ueberblendung nahtlos gemacht und per Nearest Neighbour so
# skaliert, dass die Bergkette die Flaeche zwischen Oberkante und
# Grundlinie fuellt; vom Quellhimmel bleibt nur ein schmaler Streifen
# oben sichtbar, der Gruenstreifen traegt die Dinos.  Was unten
# uebersteht (Erdrand), schneidet das Canvas ab.
# ---------------------------------------------------------
LANDSCAPE_ORIG_W = 612      # Breite der Quelldatei
LANDSCAPE_ORIG_H = 270      # Hoehe der Quelldatei
LANDSCAPE_GRASS_TOP = 246   # oberste Zeile des gruenen Grasbands im Quellbild
LANDSCAPE_SINK = 2          # Fuesse stehen so viele (Quell-)Pixel im Gras
LANDSCAPE_SKY_CROP = 80     # so viele Quellzeilen Himmel fallen oben weg
LANDSCAPE_TOP_GAP = 3       # Bild ragt so weit oben ueber die Kante
LANDSCAPE_SEAM = 60         # Breite der Ueberblendnaht (Quellspalten)
try:
    _land_px = _png_decode(ASSET_PNG["landschaft_endlos"])
    _land_px = _make_seamless(_land_px, LANDSCAPE_SEAM)
    LANDSCAPE_PX = _land_px[LANDSCAPE_SKY_CROP:]
except (KeyError, OSError, ValueError, zlib.error, struct.error):
    LANDSCAPE_PX = None    # fehlt oder unlesbar: Szene ohne Hintergrund

# Baumkachel (Werkzeug: tools/make_tree_tile.py): kontinuierlicher Mix der
# 9 Baeume in Quellmassstab des Landschaftsbilds - wird mit demselben
# Faktor wie die Landschaft skaliert und als eigene Ebene darueber
# gescrollt (Baumfuesse leicht unter der Grundlinie, im Gras).
TREE_TILE_SPEED = 5.8      # Pixel pro Sekunde (wie frueher die Baumreihe)
TREE_TILE_SINK = 3         # Stammfuss so viele Pixel unter der Grundlinie
                           # (Wurzeln im Boden - alle Baeume auf einer Hoehe)
try:
    TREE_TILE_PX = _png_decode(ASSET_PNG["baum_kachel"])
except (KeyError, OSError, ValueError, zlib.error, struct.error):
    TREE_TILE_PX = None    # Kachel fehlt oder unlesbar: Ebene entfaellt

# Fern- und Vordergrundkacheln (Werkzeug: tools/make_vegetation_tiles.py):
# kleine Pflanzen/Felsen (ferne Ebene, zwischen Landschaft und Baumreihe)
# bzw. groessere Pflanzen (Vordergrund, vor den Dinos) im Quellmassstab
# des Landschaftsbilds - werden mit demselben Faktor skaliert.
BG_FAR_TILE_SPEED = 4.2    # Pixel pro Sekunde (zwischen Landschaft und Baumreihe)
BG_FAR_TILE_LIFT = 0       # Unterkante 1 Pixel unter der Grundlinie
FRONT_TILE_SPEED = 9.0     # naeher als die Dinos -> schneller
FRONT_TILE_SINK = 5        # Unterkante so viele Pixel unter der Grundlinie
                           # (Basis der Pflanzen im Boden)
for _veg_name, _veg_var in (("hintergrund_kachel", "BG_FAR_TILE_PX"),
                            ("vordergrund_kachel", "FRONT_TILE_PX")):
    try:
        globals()[_veg_var] = _png_decode(ASSET_PNG[_veg_name])
    except (KeyError, OSError, ValueError, zlib.error, struct.error):
        globals()[_veg_var] = None    # Kachel fehlt: Ebene entfaellt



class _DinoRunner:
    """Ein Dino auf der Animationsfläche (zwei Phasen, eine Laufrichtung)."""

    def __init__(self, canvas, spec, photos, direction, x, top):
        self.canvas = canvas
        self.spec = spec
        self.dir = direction          # 1 = läuft nach rechts, -1 = nach links
        self.photos = photos          # {1: (Phase1, Phase2), -1: (...)}
        self.x = float(x)
        self.top = top
        self.frame = 0
        self.clock = 0.0
        self.item = canvas.create_image(round(self.x), top, anchor="nw",
                                        image=self.photos[self.dir][0],
                                        tags="dino")

    @property
    def width(self):
        return self.spec["w"]

    def step(self, dt):
        self.x += self.dir * self.spec["speed"] * dt
        self.clock += dt * 1000.0
        if self.clock >= self.spec["frame_ms"]:
            self.clock -= self.spec["frame_ms"]
            phases = self.photos[self.dir]
            if len(phases) > 1:          # mehrphasige Figuren wechseln
                self.frame ^= 1
                self.canvas.itemconfigure(self.item, image=phases[self.frame])
        self.canvas.coords(self.item, round(self.x), self.top)

    def gone(self, scene_w):
        return self.x > scene_w + 2 or self.x + self.width < -2


class _DinoScene:
    """Animationsfläche im Header.

    Lässt zufällig Dinos von links oder rechts hereinlaufen; sie überqueren
    die Fläche und verschwinden wieder. Jeder Typ kommt höchstens einmal
    gleichzeitig vor, es dürfen also alle Arten parallel unterwegs sein.
    Tempo: langsame Riesen zuerst, Raptor und Pteranodon flott;
    der Pteranodon fliegt oben.
    Ebenen von hinten nach vorn: Landschaft (langsam), Baumreihe
    (schneller), Dinos.  Beide Hintergründe laufen nach links.
    """

    TICK_MS = 40
    MAX_RUNNERS = len(DINO_RUNNERS)   # alle Arten gleichzeitig möglich
    SPAWN_MIN_MS = 1500
    SPAWN_MAX_MS = 4200
    ENTRY_MARGIN = 70
    BG_SPEED = 3.0                # Panorama: Pixel pro Sekunde (langsam)
    BG_SCALE = BG_SCALE           # Berge in doppelter Groesse
    BG_SUBSTEPS = 4               # Zwischenbilder je Pixel (0,25 px = ruckelfrei)

    def __init__(self, parent, width=180, height=40):
        self.w = width
        self.ground_y = height - 4
        self.canvas = tk.Canvas(parent, width=width, height=height,
                                bg=BG, highlightthickness=0)
        self.runners = []
        self._line = None
        self._bg_items = []
        self._bg_x = 0.0
        self._bg_built = None         # (Flaechenbreite, Grundlinie) des Aufbaus
        self._bg_k = -1               # aktuell gezeigtes Zwischenbild
        self._bg_photos = []          # leer, bis _refresh_bg Landschaft findet
        self._bg_w = self._bg_h = 0
        self._bands = []              # Vegetationsreihen: fern, Baumreihe, Vordergrund
        self._refresh_bg()            # baut Hintergrund + Baumreihe auf
        self.spawn_clock = 250        # erster Dino kommt gleich
        self.photos = self._build_photos()
        self.canvas.bind("<Configure>", self._on_resize)
        self._draw_ground()
        self._layout_bg()
        self._layout_bands()
        self._tick()

    # -- Vorbereitung ------------------------------------------------
    @property
    def dino_h(self):
        return DINO_H

    @property
    def scene_h(self):
        """Platz ueber der Grundlinie, den die Ebenen brauchen."""
        return max(DINO_H, BG_GAP + self._bg_h)

    def _build_photos(self):
        """Beide Phasen jeder Figur in beiden Laufrichtungen vorrendern."""
        photos = {}
        try:
            for spec in DINO_RUNNERS:
                natural_right = spec["faces"] == "right"
                variants = {}
                for direction in (1, -1):
                    phases = _walk_phases(spec["frames"][0], spec["faces"],
                                          spec["fly"])
                    if (direction == 1) != natural_right:
                        phases = tuple(_flip_sprite(p) for p in phases)
                    variants[direction] = tuple(
                        tk.PhotoImage(data=_sprite_png(
                            _scale_sprite(p, spec["zoom"])))
                        for p in phases)
                photos[spec["name"]] = variants
        except tk.TclError:
            print("Hinweis: PNG-Sprites werden von diesem Tk nicht "
                  "unterstützt - Kopfzeilen-Animation ohne Dinos.",
                  file=sys.stderr)
            return {}
        return photos

    def _build_bg(self):
        """Landschaftskachel fuer die Flaeche aufbereiten + Zwischenbilder.

        Der Massstab richtet sich nach der Hoehe: die Bergkette fuellt die
        Flaeche zwischen Oberkante und Grundlinie, der Quellhimmel ist bis
        auf einen schmalen Streifen abgeschnitten.  Horizontal wird zyklisch
        skaliert - die Kachel ist durch die Ueberblendnaht nahtlos.

        Setzt neben den drei Rueckgabewerten auch self._bg_s (Massstab).
        """
        if not LANDSCAPE_PX:
            return [], 0, 0
        band = (LANDSCAPE_GRASS_TOP - LANDSCAPE_SKY_CROP
                + LANDSCAPE_SINK)
        s = (self.ground_y + LANDSCAPE_TOP_GAP) / band
        self._bg_s = s
        px = _scale_to_width(LANDSCAPE_PX,
                             max(8, round(len(LANDSCAPE_PX[0]) * s)))
        try:
            photos = [tk.PhotoImage(data=_png_pixels(
                _shift_columns(px, k / self.BG_SUBSTEPS)))
                for k in range(self.BG_SUBSTEPS)]
        except tk.TclError:
            return [], 0, 0         # Tk ohne PNG-Unterstuetzung
        return photos, len(px[0]), len(px)       # Masse des skalierten Bilds

    @property
    def _bg_y(self):
        """Oberkante des Landschaftsbilds: das Grasband liegt LANDSCAPE_SINK
        (Quell-)Pixel unter der Grundlinie - die Dinos laufen im Gras.
        Da der Massstab an der Flaechenhoehe haengt, ist das genau der
        Betrag, mit dem das Bild oben uebersteht (LANDSCAPE_TOP_GAP)."""
        return (self.ground_y
                - round((LANDSCAPE_GRASS_TOP - LANDSCAPE_SKY_CROP
                         + LANDSCAPE_SINK) * self._bg_s))

    def _layout_bg(self):
        """Panorama so oft kacheln, dass die Flaeche lueckenlos gefuellt ist."""
        for item in self._bg_items:
            self.canvas.delete(item)
        self._bg_items = []
        if not self._bg_photos:
            return
        self._bg_k = -1
        for i in range(self.w // self._bg_w + 2):
            self._bg_items.append(self.canvas.create_image(
                0, self._bg_y, anchor="nw", image=self._bg_photos[0],
                tags="bg"))
        self._restack()
        self._scroll_bg(0.0)

    def _scroll_bg(self, dt):
        """Panorama nach links schieben - in Viertelpixel-Schritten.

        Ganzzahlige Kachel-Abstaende (kein Springen einzelner Kacheln) und
        vorgerenderte Zwischenbilder fuer den Rest: dadurch wandert das Bild
        bei 3 px/s zwoelfmal pro Sekunde weiter statt nur dreimal.
        """
        if not self._bg_items:
            return
        self._bg_x = (self._bg_x + self.BG_SPEED * dt) % self._bg_w
        units = round(self._bg_x * self.BG_SUBSTEPS)
        x0, k = divmod(units, self.BG_SUBSTEPS)
        if k != self._bg_k:
            self._bg_k = k
            for item in self._bg_items:
                self.canvas.itemconfigure(item, image=self._bg_photos[k])
        for i, item in enumerate(self._bg_items):
            self.canvas.coords(item, i * self._bg_w - x0, self._bg_y)

    def _build_band(self, band, width, colors):
        """Vegetationsreihe als ein Bild (unterkantenbuendig)."""
        h = max(len(sprite) for sprite, _ in band)
        px = [[(0, 0, 0, 0)] * width for _ in range(h)]
        for sprite, x0 in band:
            pad = h - len(sprite)
            palette = _palette_for(sprite, colors)
            for y, row in enumerate(sprite):
                for x, index in enumerate(row):
                    if 0 < index < len(palette):
                        # Erst aufloesen, dann komponieren: gleiche Indizes
                        # zweier Shapes koennen verschiedene RGB-Farben haben.
                        px[pad + y][(x0 + x) % width] = palette[index]
        try:
            photo = tk.PhotoImage(data=_png_pixels(px))
        except tk.TclError:
            return None, 0
        return photo, h

    def _band_top(self, band):
        """Oberkante einer Reihe: Standlinie band['lift'] ueber den Dinos."""
        return self.ground_y - band["lift"] + 1 - band["h"]

    def _layout_bands(self):
        """Alle Vegetationsreihen so oft kacheln, dass die Flaeche gefuellt ist."""
        for band in self._bands:
            for item in band["items"]:
                self.canvas.delete(item)
            band["items"] = []
            if not band["photo"]:
                continue
            for _ in range(self.w // band["w"] + 2):
                band["items"].append(self.canvas.create_image(
                    0, self._band_top(band), anchor="nw",
                    image=band["photo"], tags=band["tag"]))
            self._scroll_band(band, 0.0)
        self._restack()

    def _scroll_band(self, band, dt):
        """Reihe nach links schieben - je weiter hinten, desto langsamer."""
        if not band["items"]:
            return
        band["x"] = (band["x"] + band["speed"] * dt) % band["w"]
        x0 = round(band["x"])
        top = self._band_top(band)
        for i, item in enumerate(band["items"]):
            self.canvas.coords(item, i * band["w"] - x0, top)

    def _scroll_bands(self, dt):
        for band in self._bands:
            self._scroll_band(band, dt)

    def _restack(self):
        """Ebenen von hinten nach vorn: Berge, Reihen, Linie, Dinos, Vordergrund."""
        self.canvas.tag_lower("bg")
        self.canvas.tag_raise("bg_far")
        self.canvas.tag_raise("trees")
        self.canvas.tag_raise("ground")
        self.canvas.tag_raise("dino")
        self.canvas.tag_raise("front")

    def _fly(self, spec):
        """Flughoehe ueber der Grundlinie in Pixel ('canopy' = so hoch wie
        moeglich: direkt unter die obere Kante der Animationsflaeche)."""
        if spec["fly"] == "canopy":
            return max(1, self.ground_y - spec["foot"] - 2)
        return spec["fly"]

    def _top_for(self, spec):
        """Oberkante (y) des Sprites bei der aktuellen Grundlinie."""
        foot = spec["foot"]
        fly = self._fly(spec)
        if fly:
            base = max(foot + 1, self.ground_y - fly)
        else:
            base = self.ground_y - 1
        return base - foot

    def _draw_ground(self):
        if self._line is not None:
            self.canvas.delete(self._line)
        self._line = self.canvas.create_line(0, self.ground_y, self.w,
                                             self.ground_y, fill=BORDER,
                                             tags="ground")
        self._restack()

    # -- Steuerung ---------------------------------------------------
    def set_ground(self, y):
        """Grundlinie im Canvas setzen (z. B. auf die Unterkante der Unterzeile)."""
        self.ground_y = int(y)
        self._refresh_bg()
        self._draw_ground()
        self._layout_bg()
        self._layout_bands()
        for r in self.runners:
            r.top = self._top_for(r.spec)
            self.canvas.coords(r.item, round(r.x), r.top)

    def _refresh_bg(self):
        """Landschaft neu aufbauen, wenn Flaeche/Grundlinie sich veraendert haben.

        Der Massstab des Landschaftsbilds haengt an der Flaechenhoehe
        (Grundlinie), nicht an der Breite - deshalb der Vergleich ueber
        beide Werte.
        """
        key = (self.w, self.ground_y)
        if LANDSCAPE_PX and self._bg_built != key:
            self._bg_photos, self._bg_w, self._bg_h = self._build_bg()
            self._bg_built = key
            self._build_tree_band()
            self._build_veg_bands()

    def _build_tree_band(self):
        """Baumkachel mit dem Massstab der Landschaft skalieren + Ebene setzen.

        Gleicher Faktor wie das Landschaftsbild (self._bg_s): die Baeume
        erscheinen genau so hoch wie die Baeume im Landschaftsbild.  Die
        Ebene laeuft schneller als die Landschaft und langsamer als die
        Dinos (Tiefe); die Baumfuesse stehen lift=0, also 1 Pixel unter
        der Grundlinie, im Gras.
        """
        if not TREE_TILE_PX or not LANDSCAPE_PX:
            self._bands = []
            return
        tile = _scale_to_width(
            TREE_TILE_PX,
            max(8, round(len(TREE_TILE_PX[0]) * self._bg_s)))
        try:
            photo = tk.PhotoImage(data=_png_pixels(tile))
        except tk.TclError:
            self._bands = []
            return
        self._bands = [{"tag": "trees", "photo": photo,
                        "w": len(tile[0]), "h": len(tile), "lift": -TREE_TILE_SINK,
                        "speed": TREE_TILE_SPEED, "x": 0.0, "items": []}]

    def _build_veg_bands(self):
        """Fern- und Vordergrund-Ebene aus den Vegetationskacheln aufbauen.

        Beide folgen dem Landschaftsmassstab (self._bg_s): die ferne Ebene
        (kleine Pflanzen/Felsen) liegt zwischen Landschaft und Baumreihe,
        die Vordergrund-Ebene (groessere Pflanzen) vor den Dinos, mit der
        Unterkante im Boden.  Fehlt eine Kachel, entfaellt ihre Ebene.
        """
        bands = []
        for tile_px, tag, speed, lift in (
                (BG_FAR_TILE_PX, "bg_far", BG_FAR_TILE_SPEED, BG_FAR_TILE_LIFT),
                (FRONT_TILE_PX, "front", FRONT_TILE_SPEED, -FRONT_TILE_SINK)):
            if not tile_px or not self._bg_s:
                continue
            scaled = _scale_to_width(
                tile_px, max(8, round(len(tile_px[0]) * self._bg_s)))
            try:
                photo = tk.PhotoImage(data=_png_pixels(scaled))
            except tk.TclError:
                continue
            bands.append({"tag": tag, "photo": photo, "w": len(scaled[0]),
                          "h": len(scaled), "lift": lift, "speed": speed,
                          "x": 0.0, "items": []})
        far = [band for band in bands if band["tag"] == "bg_far"]
        front = [band for band in bands if band["tag"] == "front"]
        self._bands = far + self._bands + front

    def _on_resize(self, event):
        self.w = max(40, event.width)
        self._refresh_bg()
        self._draw_ground()
        self._layout_bg()
        self._layout_bands()

    def _entry_free(self, direction):
        """Ist der Rand frei, an dem der Dino auftauchen soll?"""
        for r in self.runners:
            if direction > 0 and r.x < self.ENTRY_MARGIN:
                return False
            if direction < 0 and r.x + r.width > self.w - self.ENTRY_MARGIN:
                return False
        return True

    def _spawn(self):
        """Nächsten Dino wählen - jeder Typ nur einmal gleichzeitig."""
        if not self.photos or len(self.runners) >= self.MAX_RUNNERS:
            return
        aktiv = {r.spec["name"] for r in self.runners}
        frei = [s for s in DINO_RUNNERS if s["name"] not in aktiv]
        if not frei:
            return
        spec = random.choice(frei)
        # erst die zufällig gewählte Richtung, sonst die andere versuchen
        richtungen = [1, -1]
        random.shuffle(richtungen)
        direction = next((d for d in richtungen if self._entry_free(d)), None)
        if direction is None:
            return
        x = -spec["w"] if direction > 0 else self.w
        self.runners.append(_DinoRunner(self.canvas, spec,
                                        self.photos[spec["name"]],
                                        direction, x, self._top_for(spec)))
        self._restack()          # Vordergrund bleibt vor den Dinos

    def _tick(self):
        dt = self.TICK_MS / 1000.0
        self._scroll_bg(dt)
        self._scroll_bands(dt)
        for r in list(self.runners):
            r.step(dt)
            if r.gone(self.w):
                self.canvas.delete(r.item)
                self.runners.remove(r)
        self.spawn_clock -= self.TICK_MS
        if self.spawn_clock <= 0:
            self._spawn()
            self.spawn_clock = random.randint(self.SPAWN_MIN_MS,
                                             self.SPAWN_MAX_MS)
        self.canvas.after(self.TICK_MS, self._tick)


# ---------------------------------------------------------
# Header
# ---------------------------------------------------------
header = tk.Frame(root, bg=BG)
header.pack(fill="x", padx=18, pady=(12, 6))
tk.Label(header, text="🦖", bg=BG, fg=TEXT,
         font=(F(18))).pack(side="left", anchor="s")
title_box = tk.Frame(header, bg=BG)
title_box.pack(side="left", anchor="s", padx=(10, 14))
#                                        ~16 px bis zur Animation
ttk.Label(title_box, text="ARK ASA", style="Header.TLabel").pack(anchor="w")
sub_label = ttk.Label(title_box, text="Client Configuration\nManager (CCM)",
                      style="Sub.TLabel", justify="left")
sub_label.pack(anchor="w")
ttk.Label(header, text="v1.0",
          style="Sub.TLabel").pack(side="right", anchor="s")

# Animationsfläche: Dinos laufen zufällig von links oder rechts herein.
# Das Canvas füllt den freien Platz, die Grundlinie liegt auf der Unterkante
# der Unterzeile (ca. 16 px Abstand zur Schrift links).
dino_scene = _DinoScene(header, width=180, height=SCENE_H + 2)
dino_scene.canvas.pack(side="right", fill="both", expand=True, padx=(0, 10))


def align_dino_ground():
    """Grundlinie der Animation auf die Unterkante der Unterzeile legen."""
    height = dino_scene.canvas.winfo_height()
    if height <= 1:                    # Canvas noch nicht vermessen
        root.after(50, align_dino_ground)
        return
    bottom = (sub_label.winfo_rooty() - dino_scene.canvas.winfo_rooty()
              + sub_label.winfo_height())
    bottom = max(bottom, dino_scene.scene_h + 2)   # Platz fuer alle Ebenen
    dino_scene.set_ground(min(bottom, height - 2))


root.update_idletasks()
align_dino_ground()
root.after(60, align_dino_ground)     # nach dem ersten Mapping nachziehen

divider = tk.Frame(root, bg=BORDER, height=1)
divider.pack(fill="x", padx=18, pady=(6, 12))

body = tk.Frame(root, bg=BG)
body.pack(fill="both", expand=True, padx=18, pady=(0, 16))

# ---------------------------------------------------------
# Karte 1: Neue Sicherung
# ---------------------------------------------------------
card1 = _card(body)
card1.pack(fill="x", pady=(0, 10))
_section_label(card1, "NEUE SICHERUNG")

entry_name = ttk.Entry(card1)
entry_name.grid(row=1, column=0, columnspan=2, sticky="we", padx=14, pady=(8, 4))

warning_label = ttk.Label(card1, text="", style="Warn.TLabel", anchor="w")
warning_label.grid(row=2, column=0, columnspan=2, sticky="we", padx=14)


def validate_name(*args):
    name = entry_name.get()
    if 0 < len(name.strip()) < 10:
        warning_label.config(text="⚠  Der Name muss mindestens 10 Zeichen lang sein.")
    else:
        warning_label.config(text="")


entry_name.bind("<KeyRelease>", validate_name)

btn_create = ttk.Button(card1, text="  Sicherung erstellen", style="Primary.TButton", command=lambda: create_backup(entry_name.get()))
if ICONS:
    btn_create.config(image=ICONS["save"], compound="left")
btn_create.grid(row=3, column=0, columnspan=2, sticky="we", padx=14, pady=(4, 12))
card1.columnconfigure(0, weight=1)

# ---------------------------------------------------------
# Karte 2: Vorhandene Sicherungen
# ---------------------------------------------------------
card2 = _card(body)
card2.pack(fill="x", pady=(0, 10))
_section_label(card2, "VORHANDENE SICHERUNGEN")

backup_var = tk.StringVar(root)


def on_backup_selected(*args):
    selected = backup_var.get()
    if selected:
        # Datum am Anfang ersetzen (YYYY-MM-DD durch heutiges Datum)
        today = datetime.date.today().strftime("%Y-%m-%d")
        # Ersetze altes Datum am Anfang mit dem heutigen Datum
        new_name = re.sub(r'^\d{4}-\d{2}-\d{2}\s+', today + ' ', selected)
        # Zähler auf #1 zurücksetzen (#N durch #1)
        new_name = re.sub(r'#\d+', '#1', new_name)
        # Prüfen, ob Name existiert und ggf. Zähler erhöhen.
        # Achtung: existiert kein '#N' im Namen, darf die Schleife nicht laufen,
        # sonst terminiert re.sub nie und die GUI friert ein.
        base = new_name
        counter = 1
        while os.path.exists(os.path.join(SAVES_DIR, f"{new_name}.zip")):
            counter += 1
            if '#' in base:
                new_name = re.sub(r'#\d+', f'#{counter}', base)
            else:
                new_name = f"{base} #{counter}"
            if counter > 9999:      # Sicherheitsnetz gegen Endlosschleife
                break
        entry_name.delete(0, tk.END)
        entry_name.insert(0, new_name)


backup_dropdown = ttk.Combobox(card2, textvariable=backup_var, state="readonly")
backup_dropdown.grid(row=1, column=0, columnspan=2, sticky="we", padx=14, pady=(8, 8))
backup_var.trace_add("write", on_backup_selected)

btn_open = ttk.Button(card2, text="  Ordner öffnen", command=open_save_dir)
if ICONS:
    btn_open.config(image=ICONS["folder"], compound="left")
btn_open.grid(row=1, column=2, padx=(0, 14), pady=(8, 8), sticky="e")

btn_restore = ttk.Button(card2, text="  Wiederherstellen", command=lambda: restore_backup(backup_var.get()))
if ICONS:
    btn_restore.config(image=ICONS["restore"], compound="left")
btn_restore.grid(row=2, column=0, sticky="we", padx=14, pady=(0, 4))

btn_duplicate = ttk.Button(card2, text="  Duplizieren", command=duplicate_backup)
if ICONS:
    btn_duplicate.config(image=ICONS["copy"], compound="left")
btn_duplicate.grid(row=2, column=1, sticky="we", padx=(14, 14), pady=(0, 4))

btn_info = ttk.Button(
    card2, text="  Backup-Info",
    command=lambda: show_backup_info(
        root, backup_var.get(), SAVES_DIR, BACKUP_INFO_CACHE))
if ICONS:
    btn_info.config(image=ICONS["info"], compound="left")
btn_info.grid(row=2, column=2, sticky="e", padx=(0, 14), pady=(0, 4))
card2.columnconfigure(0, weight=1)
card2.columnconfigure(1, weight=1)

# ---------------------------------------------------------
# Karte 3: ARK Client
# ---------------------------------------------------------
card3 = _card(body)
card3.pack(fill="x")
_section_label(card3, "ARK CLIENT")

btn_launch = ttk.Button(card3, text="  ARK starten", command=launch_ark)
if ICONS:
    btn_launch.config(image=ICONS["play"], compound="left")
btn_launch.grid(row=1, column=0, sticky="w", padx=(14, 6), pady=(8, 6))

btn_stop = ttk.Button(card3, text="  ARK beenden", command=stop_ark)
if ICONS:
    btn_stop.config(image=ICONS["stop"], compound="left")
btn_stop.grid(row=1, column=1, sticky="w", padx=(0, 14), pady=(8, 6))

resource_label = ttk.Label(card3, text="●  Systemressourcen: wird geladen …", style="Status.TLabel", foreground=MUTED, anchor="w")
resource_label.grid(row=2, column=0, columnspan=2, sticky="we", padx=14, pady=(0, 12))


# ---------------------------------------------------------
# Automatischer Backup-Namensvorschlag
# ---------------------------------------------------------
def suggest_backup_name():
    today = datetime.date.today().strftime("%Y-%m-%d")
    counter = 1
    while True:
        suggestion = f"{today} #{counter} Backup"
        if not os.path.exists(os.path.join(SAVES_DIR, f"{suggestion}.zip")):
            entry_name.delete(0, tk.END)
            entry_name.insert(0, suggestion)
            break
        counter += 1


# ---------------------------------------------------------
# Prüft ob der ARK Client läuft
# ---------------------------------------------------------
def ark_is_running():
    return bool(_ark_processes())


# ---------------------------------------------------------
# Periodische Updates
# ---------------------------------------------------------
def update_resources():
    running, cpu, ram = _ark_status()
    _set_status_label(running, cpu, ram)
    _detect_ark_exit(running)
    root.after(3000, update_resources)


def update_backup_list():
    try:
        backups = sorted(f[:-4] for f in os.listdir(SAVES_DIR) if f.endswith('.zip'))
    except Exception:
        backups = []
    backup_dropdown['values'] = backups
    if backups:
        backup_var.set(backups[0])


# ---------------------------------------------------------
# Initialisierung
# ---------------------------------------------------------
os.makedirs(SAVES_DIR, exist_ok=True)
create_initial_backup()
update_backup_list()
suggest_backup_name()
update_resources()

root.mainloop()
