# The ten-group log changes by a second route: awk, one row at a time, double precision throughout, no pandas.
# usage: gunzip -c EXTRACT.csv.gz | awk -f second_route.awk crosswalk-lines.txt -
FNR==NR { if ($1=="A") dd[$2","$3]=$4; else ten[$2]=$3; next }
FNR==1 { FS=","; w[1]=7.96;w[2]=21.08;w[3]=32.91;w[4]=42.30;w[5]=48.17;w[6]=51.83; next }
{ if ($13<=0||$15<16||$15>64||($11>=100&&$11<=499)||$17==29||$19==905) next
  wk = ($3>200800) ? w[$21+0] : $20
  x=$13*$22*wk/1750; if (x>0) { k=dd[$3","($18+0)]; if (k==""||ten[k]=="") {bad++} else e[ten[k]","$3]+=x } }
END { split("198001 199001 200001 200803 201201",s," "); split("34 33 32 31 23 22 21 13 12 11",g," ")
  print "unmatched workers", bad+0
  for(i=1;i<=10;i++){ printf "%s",g[i]; for(j=1;j<5;j++) printf "\t%.4f",100*log(e[g[i]","s[j+1]]/e[g[i]","s[j]]); print "" } }
