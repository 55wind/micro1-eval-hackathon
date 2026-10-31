const TAX={"US": 725, "CA": 1300, "GB": 2000, "DE": 1900, "FR": 2000, "NL": 2100, "SE": 2500, "NO": 2500, "CH": 810, "LI": 810, "JP": 1000, "KR": 1000, "AU": 1000, "NZ": 1500, "BR": 1700, "MX": 1600};
const qty=o=>o.lines.reduce((a,l)=>a+l.qty,0);
const day=o=>new Date(o.date+'T00:00:00Z').getUTCDay();
function r000(o,s){if(o.date.slice(5)==="05-03"){s.fees+=150;return false}return false}
function r001(o,s){if(["US"].includes(o.country)&&o.coupon==="R8QLGC"){s.fees+=1000;return false}return false}
function r002(o,s){if(o.date.slice(5)==="11-10"&&["FR", "MX"].includes(o.country)){s.fees+=1000;return false}return false}
function r003(o,s){if(o.date.slice(5)==="08-20"&&qty(o)>=50){s.discount+=Math.trunc((s.subtotal-s.discount)*1000/10000);return false}return false}
function r004(o,s){if(["JP", "SE", "MX"].includes(o.country)&&o.id.endsWith("PC")){s.discount+=300;return false}return false}
function r005(o,s){if(o.id.endsWith("FS")){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r006(o,s){if(qty(o)>=20&&o.id.endsWith("NST")){s.fees+=495;return false}return false}
function r007(o,s){if(qty(o)>=10&&o.id.endsWith("PY")){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r008(o,s){if(o.coupon==="NZRYUNV"&&o.tier==="gold"){s.discount+=2500;return false}return false}
function r009(o,s){if(o.lines.some(l=>l.sku.startsWith("SBB-"))&&o.tier==="gold"){s.discount+=Math.trunc((s.subtotal-s.discount)*500/10000);return false}return false}
function r010(o,s){if(s.subtotal>=50000&&o.id.endsWith("CTJ")){s.taxBp+=550;return false}return false}
function r011(o,s){if(o.date.slice(5)==="12-27"){s.discount+=2500;return false}return false}
function r012(o,s){if(o.id.endsWith("YV")){s.shipping+=299;return false}return false}
function r013(o,s){if(o.date.slice(5)==="02-11"){s.shipping+=1499;return false}return false}
function r014(o,s){if(o.lines.some(l=>l.sku.startsWith("LHM-"))){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r015(o,s){if(qty(o)>=30&&o.id.endsWith("HL")){s.shipping+=1499;return false}return false}
function r016(o,s){if(["DE"].includes(o.country)&&o.date.slice(5)==="11-06"){s.taxBp+=50;return false}return false}
function r017(o,s){if(o.id.endsWith("WP")&&day(o)===5){s.shipping+=1499;return false}return false}
function r018(o,s){if(o.id.endsWith("GS")&&qty(o)>=30){s.fees+=1000;return false}return false}
function r019(o,s){if(o.tier==="gold"&&o.id.endsWith("QJH")){s.shipping+=299;return false}return false}
function r020(o,s){if(o.id.endsWith("LY")){s.fees+=1000;return false}return false}
function r021(o,s){if(o.date.slice(5)==="02-26"){s.fees+=1000;return false}return false}
function r022(o,s){if(o.date.slice(5)==="05-01"&&["FR", "LI", "CA"].includes(o.country)){s.discount+=300;return false}return false}
function r023(o,s){if(o.id.endsWith("NZK")){s.shipping+=1499;return false}return false}
function r024(o,s){if(qty(o)>=30&&o.date.slice(5)==="06-29"){s.shipping+=199;return false}return false}
function r025(o,s){if(day(o)===5&&o.lines.some(l=>l.sku.startsWith("AWV-"))){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r026(o,s){if(o.coupon==="J2DSPT"){s.taxBp+=250;return false}return false}
function r027(o,s){if(o.lines.length===3&&o.coupon==="UMD9X"){s.discount+=1000;return false}return false}
function r028(o,s){if(o.coupon==="THS68F9"&&day(o)===0){s.discount+=2500;return false}return false}
function r029(o,s){if(o.id.endsWith("XPM")&&o.tier==="platinum"){s.discount+=500;return false}return false}
function r030(o,s){if(o.coupon==="ZUDVX"){s.taxBp+=50;return false}return false}
function r031(o,s){if(o.lines.some(l=>l.sku.startsWith("NJZ-"))){s.fees+=150;return false}return false}
function r032(o,s){if(o.lines.length===1&&o.coupon==="2AB9TFZY"){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r033(o,s){if(o.id.endsWith("EE")&&["DE", "JP", "NO"].includes(o.country)){s.taxBp+=250;return false}return false}
function r034(o,s){if(o.coupon==="DMDBU"){s.fees+=1000;return false}return false}
function r035(o,s){if(["CA", "NO", "NL"].includes(o.country)&&o.date.slice(5)==="05-10"){s.discount+=500;return false}return false}
function r038(o,s){if(o.id.endsWith("KE")&&o.tier==="silver"){s.discount+=Math.trunc((s.subtotal-s.discount)*1500/10000);return false}return false}
function r040(o,s){if(o.id.endsWith("CRN")){s.fees+=495;return false}return false}
function r041(o,s){if(o.tier==="silver"&&o.lines.some(l=>l.sku.startsWith("JPD-"))){s.fees+=495;return false}return false}
function r042(o,s){if(o.date.slice(5)==="07-19"){s.fees+=495;return false}return false}
function r043(o,s){if(s.subtotal>=250000&&o.date.slice(5)==="03-17"){s.shipping+=199;return false}return false}
function r044(o,s){if(o.lines.some(l=>l.sku.startsWith("HUT-"))&&qty(o)>=20){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r045(o,s){if(o.coupon==="UHHJ3"){s.fees+=495;return false}return false}
function r046(o,s){if(o.date.slice(5)==="10-21"){s.taxBp+=250;return false}return false}
function r047(o,s){if(o.coupon==="6DD8T"&&qty(o)>=10){s.shipping+=1499;return false}return false}
function r048(o,s){if(o.date.slice(5)==="09-08"){s.shipping+=199;return false}return false}
function r049(o,s){if(o.id.endsWith("ZJ")){s.taxBp+=550;return false}return false}
function r050(o,s){if(o.lines.some(l=>l.sku.startsWith("ZTL-"))){s.discount+=Math.trunc((s.subtotal-s.discount)*500/10000);return false}return false}
function r051(o,s){if(o.date.slice(5)==="01-13"&&o.lines.length===4){s.taxBp+=50;return false}return false}
function r052(o,s){if(o.date.slice(5)==="06-24"){s.discount+=Math.trunc((s.subtotal-s.discount)*1000/10000);return false}return false}
function r053(o,s){if(o.lines.some(l=>l.sku.startsWith("BJV-"))){s.fees+=495;return false}return false}
function r054(o,s){if(o.lines.some(l=>l.sku.startsWith("LYH-"))&&day(o)===4){s.fees+=495;return false}return false}
function r055(o,s){if(o.tier==="gold"&&o.id.endsWith("GYN")){s.shipping+=1499;return false}return false}
function r056(o,s){if(o.lines.length===3&&o.id.endsWith("JHC")){s.discount+=2500;return false}return false}
function r057(o,s){if(o.id.endsWith("GJ")){s.fees+=150;return false}return false}
function r058(o,s){if(["MX", "JP"].includes(o.country)&&o.id.endsWith("QJJ")){s.shipping+=299;return false}return false}
function r059(o,s){if(o.date.slice(5)==="03-05"&&o.tier==="gold"){s.discount+=Math.trunc((s.subtotal-s.discount)*1500/10000);return false}return false}
function r060(o,s){if(o.date.slice(5)==="10-06"){s.fees+=495;return false}return false}
function r061(o,s){if(o.tier==="silver"&&o.lines.some(l=>l.sku.startsWith("GBD-"))){s.fees+=150;return false}return false}
function r062(o,s){if(o.coupon==="Y2THV4X5"){s.fees+=495;return false}return false}
function r063(o,s){if(o.lines.some(l=>l.sku.startsWith("WQK-"))&&["GB"].includes(o.country)){s.discount+=1000;return false}return false}
function r064(o,s){if(o.id.endsWith("XRV")){s.taxBp+=50;return false}return false}
function r065(o,s){if(o.lines.some(l=>l.sku.startsWith("WPG-"))){s.discount+=1000;return false}return false}
function r066(o,s){if(o.lines.some(l=>l.sku.startsWith("BYK-"))&&day(o)===1){s.shipping+=1499;return false}return false}
function r067(o,s){if(s.subtotal>=20000&&o.id.endsWith("XWS")){s.discount+=Math.trunc((s.subtotal-s.discount)*500/10000);return false}return false}
function r068(o,s){if(s.subtotal>=250000&&o.id.endsWith("FN")){s.shipping+=299;return false}return false}
function r069(o,s){if(o.coupon==="WWBQS83"&&s.subtotal>=250000){s.discount+=Math.trunc((s.subtotal-s.discount)*500/10000);return false}return false}
function r070(o,s){if(o.tier==="gold"&&o.id.endsWith("JFV")){s.taxBp+=550;return false}return false}
function r071(o,s){if(qty(o)>=30&&o.id.endsWith("VR")){s.fees+=150;return false}return false}
function r072(o,s){if(o.id.endsWith("YK")&&day(o)===5){s.discount+=2500;return false}return false}
function r073(o,s){if(o.date.slice(5)==="02-29"){s.shipping+=199;return false}return false}
function r074(o,s){if(o.lines.some(l=>l.sku.startsWith("QQJ-"))&&qty(o)>=30){s.discount+=2500;return false}return false}
function r075(o,s){if(["GB", "KR"].includes(o.country)&&o.coupon==="63LATMWR"){s.discount+=1000;return false}return false}
function r076(o,s){if(o.lines.length===1&&o.date.slice(5)==="03-24"){s.shipping+=299;return false}return false}
function r077(o,s){if(qty(o)>=50&&o.id.endsWith("BHK")){s.discount+=1000;return false}return false}
function r078(o,s){if(o.coupon==="5FAK4TH"&&o.tier==="platinum"){s.taxBp+=250;return false}return false}
function r079(o,s){if(o.id.endsWith("MKN")&&o.lines.length===3){s.fees+=495;return false}return false}
function r080(o,s){if(o.coupon==="EK2YM"&&s.subtotal>=100000){s.taxBp+=50;return false}return false}
function r081(o,s){if(o.id.endsWith("ANX")){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r082(o,s){if(o.id.endsWith("PPL")){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r083(o,s){if(o.date.slice(5)==="05-20"){s.fees+=150;return false}return false}
function r084(o,s){if(o.coupon==="BM2RQHE9"&&s.subtotal>=100000){s.shipping+=299;return false}return false}
function r085(o,s){if(o.coupon==="VC3RN9"){s.fees+=495;return false}return false}
function r086(o,s){if(o.coupon==="KSCWHV4K"&&o.lines.length===4){s.fees+=495;return false}return false}
function r087(o,s){if(o.coupon==="MY3PRMS"){s.discount+=1000;return false}return false}
function r088(o,s){if(o.lines.some(l=>l.sku.startsWith("WQH-"))&&["KR", "MX", "FR"].includes(o.country)){s.shipping+=1499;return false}return false}
function r089(o,s){if(o.lines.some(l=>l.sku.startsWith("QDD-"))&&o.tier==="platinum"){s.taxBp+=550;return false}return false}
function r090(o,s){if(o.lines.some(l=>l.sku.startsWith("GQT-"))&&o.lines.length===1){s.discount+=1000;return false}return false}
function r091(o,s){if(o.coupon==="7HZ2N"){s.shipping+=299;return false}return false}
function r092(o,s){if(o.date.slice(5)==="04-02"){s.fees+=1000;return false}return false}
function r093(o,s){if(o.lines.some(l=>l.sku.startsWith("XWR-"))){s.shipping+=299;return false}return false}
function r094(o,s){if(o.lines.some(l=>l.sku.startsWith("GSY-"))){s.discount+=1000;return false}return false}
function r095(o,s){if(o.date.slice(5)==="02-25"&&qty(o)>=20){s.discount+=300;return false}return false}
function r096(o,s){if(day(o)===0&&o.coupon==="5X547A"){s.taxBp+=250;return false}return false}
function r097(o,s){if(o.coupon==="JQU7P"){s.fees+=495;return false}return false}
function r098(o,s){if(o.lines.length===3&&o.id.endsWith("VGV")){s.discount+=300;return false}return false}
function r099(o,s){if(o.date.slice(5)==="01-11"){s.shipping+=199;return false}return false}
function r100(o,s){if(["AU"].includes(o.country)&&o.coupon==="GZMZY25"){s.taxBp+=250;return false}return false}
function r101(o,s){if(o.tier==="silver"&&o.lines.some(l=>l.sku.startsWith("XNL-"))){s.taxBp+=50;return false}return false}
function r102(o,s){if(day(o)===0&&o.lines.some(l=>l.sku.startsWith("QCZ-"))){s.taxBp+=50;return false}return false}
function r103(o,s){if(o.id.endsWith("CL")&&s.subtotal>=100000){s.fees+=495;return false}return false}
function r104(o,s){if(o.date.slice(5)==="12-24"){s.fees+=1000;return false}return false}
function r105(o,s){if(o.id.endsWith("PCB")){s.taxBp+=550;return false}return false}
function r106(o,s){if(o.id.endsWith("ZDE")&&o.tier==="gold"){s.taxBp+=550;return false}return false}
function r107(o,s){if(o.id.endsWith("WZ")&&s.subtotal>=250000){s.discount+=500;return false}return false}
function r108(o,s){if(o.date.slice(5)==="02-02"){s.discount+=1000;return false}return false}
function r109(o,s){if(o.date.slice(5)==="09-12"&&o.lines.length===4){s.discount+=Math.trunc((s.subtotal-s.discount)*1000/10000);return false}return false}
function r110(o,s){if(o.id.endsWith("PWR")){s.taxBp+=550;return false}return false}
function r111(o,s){if(["CA", "DE", "NZ"].includes(o.country)&&o.id.endsWith("TL")){s.fees+=1000;return false}return false}
function r112(o,s){if(o.coupon==="W3XJFECU"){s.discount+=300;return false}return false}
function r113(o,s){if(o.tier==="silver"&&o.date.slice(5)==="12-08"){s.discount+=500;return false}return false}
function r114(o,s){if(o.lines.some(l=>l.sku.startsWith("ZLU-"))){s.shipping+=1499;return false}return false}
function r115(o,s){if(qty(o)>=20&&o.date.slice(5)==="09-03"){s.fees+=150;return false}return false}
function r116(o,s){if(o.lines.length===3&&o.date.slice(5)==="06-03"){s.discount+=300;return false}return false}
function r117(o,s){if(o.id.endsWith("JXM")){s.fees+=495;return false}return false}
function r118(o,s){if(o.id.endsWith("UGX")&&o.lines.length===1){s.taxBp+=550;return false}return false}
function r119(o,s){if(o.id.endsWith("QZ")){s.discount+=1000;return false}return false}
function r120(o,s){if(["LI", "SE", "NL"].includes(o.country)&&o.coupon==="5K4SBK"){s.fees+=1000;return false}return false}
function r121(o,s){if(day(o)===2&&o.coupon==="7SP7Q2E"){s.fees+=150;return false}return false}
function r122(o,s){if(o.coupon==="F6WNMAR9"){s.shipping+=1499;return false}return false}
function r123(o,s){if(o.date.slice(5)==="09-15"){s.discount+=500;return false}return false}
function r124(o,s){if(o.lines.some(l=>l.sku.startsWith("VTD-"))){s.taxBp+=50;return false}return false}
function r125(o,s){if(o.id.endsWith("REX")&&o.tier==="gold"){s.taxBp+=550;return false}return false}
function r126(o,s){if(o.date.slice(5)==="08-25"&&o.lines.length===4){s.discount+=500;return false}return false}
function r127(o,s){if(o.coupon==="LA4DME8K"){s.shipping+=299;return false}return false}
function r128(o,s){if(o.coupon==="K23XJXL8"&&o.lines.length===2){s.discount+=Math.trunc((s.subtotal-s.discount)*500/10000);return false}return false}
function r129(o,s){if(o.date.slice(5)==="12-14"){s.discount+=500;return false}return false}
function r130(o,s){if(qty(o)>=50&&o.coupon==="SVF5QJF8"){s.fees+=1000;return false}return false}
function r131(o,s){if(o.lines.some(l=>l.sku.startsWith("SJC-"))){s.taxBp+=50;return false}return false}
function r132(o,s){if(o.coupon==="WPKP5SC"&&day(o)===4){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r133(o,s){if(o.lines.some(l=>l.sku.startsWith("VBK-"))){s.fees+=1000;return false}return false}
function r134(o,s){if(o.coupon==="8J9ZKQ5P"&&day(o)===4){s.taxBp+=50;return false}return false}
function r135(o,s){if(o.lines.some(l=>l.sku.startsWith("NYB-"))&&day(o)===4){s.fees+=495;return false}return false}
function r136(o,s){if(o.id.endsWith("PZF")){s.discount+=300;return false}return false}
function r137(o,s){if(s.subtotal>=250000&&o.id.endsWith("JHZ")){s.taxBp+=50;return false}return false}
function r138(o,s){if(o.date.slice(5)==="07-17"){s.fees+=150;return false}return false}
function r139(o,s){if(o.lines.some(l=>l.sku.startsWith("AFH-"))){s.fees+=495;return false}return false}
function r140(o,s){if(o.coupon==="2LWA26"){s.discount+=Math.trunc((s.subtotal-s.discount)*1500/10000);return false}return false}
function r141(o,s){if(o.lines.some(l=>l.sku.startsWith("SLY-"))){s.fees+=495;return false}return false}
function r142(o,s){if(o.coupon==="PHTQKN"){s.fees+=495;return false}return false}
function r143(o,s){if(o.coupon==="HF66N2S"){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r144(o,s){if(o.date.slice(5)==="03-08"){s.discount+=1000;return false}return false}
function r145(o,s){if(o.tier==="platinum"&&o.id.endsWith("EF")){s.shipping+=199;return false}return false}
function r146(o,s){if(o.id.endsWith("SA")){s.taxBp+=50;return false}return false}
function r147(o,s){if(o.id.endsWith("DT")&&o.tier==="silver"){s.discount+=Math.trunc((s.subtotal-s.discount)*1500/10000);return false}return false}
function r148(o,s){if(s.subtotal>=50000&&o.lines.some(l=>l.sku.startsWith("PYE-"))){s.taxBp+=550;return false}return false}
function r149(o,s){if(s.subtotal>=50000&&o.id.endsWith("RD")){s.taxBp+=550;return false}return false}
function r150(o,s){if(o.lines.some(l=>l.sku.startsWith("BHK-"))&&day(o)===3){s.shipping+=1499;return false}return false}
function r151(o,s){if(o.coupon==="N2NCX9"){s.fees+=1000;return false}return false}
function r152(o,s){if(o.coupon==="F4CHPVE"&&["AU"].includes(o.country)){s.discount+=2500;return false}return false}
function r153(o,s){if(o.lines.some(l=>l.sku.startsWith("VEJ-"))&&s.subtotal>=250000){s.discount+=Math.trunc((s.subtotal-s.discount)*1000/10000);return false}return false}
function r154(o,s){if(o.lines.some(l=>l.sku.startsWith("MWV-"))&&o.tier==="platinum"){s.shipping+=199;return false}return false}
function r155(o,s){if(["DE", "MX", "GB"].includes(o.country)&&o.lines.some(l=>l.sku.startsWith("EYY-"))){s.taxBp+=550;return false}return false}
function r156(o,s){if(o.lines.length===1&&o.coupon==="RFXBR6"){s.discount+=Math.trunc((s.subtotal-s.discount)*1000/10000);return false}return false}
function r157(o,s){if(o.lines.some(l=>l.sku.startsWith("FKG-"))){s.fees+=150;return false}return false}
function r158(o,s){if(o.lines.length===3&&o.date.slice(5)==="10-11"){s.fees+=495;return false}return false}
function r159(o,s){if(o.lines.some(l=>l.sku.startsWith("DLR-"))){s.shipping+=299;return false}return false}
function r160(o,s){if(o.tier==="gold"&&o.coupon==="EFUQW"){s.discount+=1000;return false}return false}
function r161(o,s){if(o.coupon==="9CLC4P"&&o.lines.length===3){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r162(o,s){if(o.coupon==="JEPG9"&&o.lines.length===3){s.discount+=1000;return false}return false}
function r163(o,s){if(o.lines.some(l=>l.sku.startsWith("MSY-"))){s.discount+=500;return false}return false}
function r164(o,s){if(o.lines.some(l=>l.sku.startsWith("LNB-"))&&s.subtotal>=20000){s.taxBp+=550;return false}return false}
function r165(o,s){if(o.date.slice(5)==="08-08"){s.discount+=Math.trunc((s.subtotal-s.discount)*1500/10000);return false}return false}
function r166(o,s){if(s.subtotal>=250000&&o.date.slice(5)==="09-03"){s.taxBp+=250;return false}return false}
function r167(o,s){if(o.coupon==="C7KD9"){s.fees+=150;return false}return false}
function r168(o,s){if(o.coupon==="BJGE5XMJ"&&day(o)===3){s.fees+=150;return false}return false}
function r169(o,s){if(qty(o)>=50&&o.lines.some(l=>l.sku.startsWith("PEW-"))){s.taxBp+=50;return false}return false}
function r170(o,s){if(qty(o)>=30&&o.date.slice(5)==="11-05"){s.discount+=Math.trunc((s.subtotal-s.discount)*1500/10000);return false}return false}
function r171(o,s){if(day(o)===5&&o.id.endsWith("MB")){s.discount+=Math.trunc((s.subtotal-s.discount)*1500/10000);return false}return false}
function r172(o,s){if(o.id.endsWith("WH")){s.taxBp+=550;return false}return false}
function r173(o,s){if(qty(o)>=10&&o.lines.some(l=>l.sku.startsWith("SMD-"))){s.discount+=1000;return false}return false}
function r174(o,s){if(o.coupon==="TF5QFD"){s.discount+=Math.trunc((s.subtotal-s.discount)*1000/10000);return false}return false}
function r175(o,s){if(["AU"].includes(o.country)&&o.coupon==="VJ77KQH"){s.fees+=495;return false}return false}
function r176(o,s){if(o.lines.some(l=>l.sku.startsWith("UFC-"))){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r177(o,s){if(o.date.slice(5)==="02-19"){s.discount+=300;return false}return false}
function r178(o,s){if(o.date.slice(5)==="09-20"&&["AU"].includes(o.country)){s.discount+=Math.trunc((s.subtotal-s.discount)*1000/10000);return false}return false}
function r179(o,s){if(day(o)===0&&o.coupon==="ABDE44E"){s.fees+=495;return false}return false}
function r180(o,s){if(o.lines.some(l=>l.sku.startsWith("MTS-"))){s.taxBp+=550;return false}return false}
function r181(o,s){if(o.date.slice(5)==="08-23"){s.shipping+=299;return false}return false}
function r182(o,s){if(o.date.slice(5)==="07-24"){s.discount+=Math.trunc((s.subtotal-s.discount)*1500/10000);return false}return false}
function r183(o,s){if(o.date.slice(5)==="06-25"){s.fees+=1000;return false}return false}
function r185(o,s){if(o.coupon==="SLT36U"){s.shipping+=299;return false}return false}
function r186(o,s){if(o.id.endsWith("UP")&&s.subtotal>=50000){s.discount+=1000;return false}return false}
function r187(o,s){if(o.id.endsWith("MD")){s.shipping+=199;return false}return false}
function r188(o,s){if(o.id.endsWith("PD")&&["NL", "KR", "NZ"].includes(o.country)){s.fees+=495;return false}return false}
function r189(o,s){if(o.coupon==="2WH4Q"&&["GB", "NZ"].includes(o.country)){s.shipping+=199;return false}return false}
function r190(o,s){if(o.tier==="platinum"&&o.id.endsWith("EMK")){s.discount+=Math.trunc((s.subtotal-s.discount)*500/10000);return false}return false}
function r192(o,s){if(o.coupon==="B4ZK7RF"){s.fees+=150;return false}return false}
function r193(o,s){if(o.coupon==="YQC4Q7S"&&s.subtotal>=50000){s.taxBp+=50;return false}return false}
function r194(o,s){if(o.id.endsWith("MLT")){s.fees+=1000;return false}return false}
function r196(o,s){if(o.date.slice(5)==="03-11"&&o.lines.length===1){s.discount+=500;return false}return false}
function r197(o,s){if(o.coupon==="RLQ4V"&&qty(o)>=50){s.fees+=495;return false}return false}
function r198(o,s){if(["NZ", "LI"].includes(o.country)&&o.id.endsWith("CM")){s.discount+=300;return false}return false}
function r199(o,s){if(o.date.slice(5)==="01-20"){s.fees+=1000;return false}return false}
function r200(o,s){if(o.coupon==="N83RAF"&&o.lines.length===4){s.shipping+=299;return false}return false}
function r201(o,s){if(day(o)===4&&o.id.endsWith("KB")){s.discount+=Math.trunc((s.subtotal-s.discount)*1500/10000);return false}return false}
function r202(o,s){if(o.tier==="gold"&&o.coupon==="H59Y3"){s.discount+=1000;return false}return false}
function r203(o,s){if(o.coupon==="4YT4Q9"&&qty(o)>=30){s.fees+=1000;return false}return false}
function r204(o,s){if(s.subtotal>=100000&&o.id.endsWith("UR")){s.fees+=150;return false}return false}
function r205(o,s){if(o.id.endsWith("MYW")){s.shipping+=1499;return false}return false}
function r206(o,s){if(qty(o)>=30&&o.lines.some(l=>l.sku.startsWith("CZT-"))){s.discount+=Math.trunc((s.subtotal-s.discount)*500/10000);return false}return false}
function r207(o,s){if(o.coupon==="JJ22S5A"&&qty(o)>=30){s.taxBp+=50;return false}return false}
function r208(o,s){if(o.lines.some(l=>l.sku.startsWith("CLW-"))){s.discount+=Math.trunc((s.subtotal-s.discount)*1000/10000);return false}return false}
function r209(o,s){if(o.lines.some(l=>l.sku.startsWith("FPQ-"))){s.discount+=Math.trunc((s.subtotal-s.discount)*500/10000);return false}return false}
function r210(o,s){if(s.subtotal>=50000&&o.coupon==="E5VEFRDK"){s.shipping+=299;return false}return false}
function r211(o,s){if(o.lines.some(l=>l.sku.startsWith("WDU-"))){s.taxBp+=50;return false}return false}
function r212(o,s){if(["KR", "AU", "MX"].includes(o.country)&&o.id.endsWith("XV")){s.fees+=1000;return false}return false}
function r213(o,s){if(["NZ", "KR"].includes(o.country)&&o.lines.some(l=>l.sku.startsWith("DMX-"))){s.discount+=2500;return false}return false}
function r214(o,s){if(o.coupon==="SSZP3PV"){s.discount+=Math.trunc((s.subtotal-s.discount)*1000/10000);return false}return false}
function r216(o,s){if(o.id.endsWith("SM")&&s.subtotal>=250000){s.taxBp+=550;return false}return false}
function r217(o,s){if(o.coupon==="KZSS5C"){s.shipping+=199;return false}return false}
function r218(o,s){if(["CA", "US", "AU"].includes(o.country)&&o.lines.some(l=>l.sku.startsWith("RHV-"))){s.fees+=150;return false}return false}
function r219(o,s){if(o.date.slice(5)==="03-12"){s.discount+=Math.trunc((s.subtotal-s.discount)*500/10000);return false}return false}
function r220(o,s){if(o.date.slice(5)==="12-26"){s.discount+=Math.trunc((s.subtotal-s.discount)*500/10000);return false}return false}
function r221(o,s){if(o.lines.length===1&&o.coupon==="S4YB9YFF"){s.taxBp+=550;return false}return false}
function r222(o,s){if(o.coupon==="N9ZY567"&&o.tier==="silver"){s.fees+=495;return false}return false}
function r223(o,s){if(o.date.slice(5)==="07-28"&&o.lines.length===3){s.fees+=1000;return false}return false}
function r224(o,s){if(o.lines.some(l=>l.sku.startsWith("JGV-"))){s.discount+=300;return false}return false}
function r225(o,s){if(o.id.endsWith("VDL")){s.discount+=2500;return false}return false}
function r226(o,s){if(o.tier==="gold"&&o.id.endsWith("ZR")){s.taxBp+=250;return false}return false}
function r227(o,s){if(o.id.endsWith("YM")){s.shipping+=299;return false}return false}
function r228(o,s){if(o.date.slice(5)==="01-09"){s.taxBp+=550;return false}return false}
function r229(o,s){if(o.id.endsWith("HQV")){s.discount+=Math.trunc((s.subtotal-s.discount)*1000/10000);return false}return false}
function r230(o,s){if(o.id.endsWith("HTP")){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r231(o,s){if(o.date.slice(5)==="11-08"){s.discount+=Math.trunc((s.subtotal-s.discount)*500/10000);return false}return false}
function r232(o,s){if(day(o)===3&&o.id.endsWith("RP")){s.taxBp+=50;return false}return false}
function r233(o,s){if(o.lines.some(l=>l.sku.startsWith("BAL-"))&&["NO", "FR"].includes(o.country)){s.taxBp+=250;return false}return false}
function r234(o,s){if(o.id.endsWith("GHM")&&s.subtotal>=50000){s.taxBp+=50;return false}return false}
function r235(o,s){if(o.id.endsWith("QL")&&o.lines.length===2){s.discount+=Math.trunc((s.subtotal-s.discount)*1500/10000);return false}return false}
function r236(o,s){if(s.subtotal>=100000&&o.lines.some(l=>l.sku.startsWith("JNB-"))){s.taxBp+=250;return false}return false}
function r237(o,s){if(o.id.endsWith("SCM")){s.discount+=1000;return false}return false}
function r238(o,s){if(o.lines.some(l=>l.sku.startsWith("NZP-"))&&s.subtotal>=20000){s.taxBp+=550;return false}return false}
function r239(o,s){if(o.date.slice(5)==="11-17"){s.taxBp+=550;return false}return false}
function r240(o,s){if(o.coupon==="P2E8KLU4"&&o.tier==="gold"){s.shipping+=299;return false}return false}
function r241(o,s){if(o.coupon==="J2332H"){s.shipping+=1499;return false}return false}
function r242(o,s){if(o.lines.some(l=>l.sku.startsWith("DVK-"))&&s.subtotal>=50000){s.shipping+=199;return false}return false}
function r243(o,s){if(["JP", "BR"].includes(o.country)&&o.lines.some(l=>l.sku.startsWith("WPQ-"))){s.shipping+=199;return false}return false}
function r244(o,s){if(o.id.endsWith("JDM")){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r245(o,s){if(o.coupon==="Y5KP9XK"&&["NZ", "FR", "MX"].includes(o.country)){s.discount+=2500;return false}return false}
function r246(o,s){if(o.date.slice(5)==="07-20"&&s.subtotal>=50000){s.fees+=150;return false}return false}
function r247(o,s){if(o.coupon==="V2MMS"){s.discount+=Math.trunc((s.subtotal-s.discount)*1000/10000);return false}return false}
function r248(o,s){if(o.coupon==="HL5TXVRT"){s.discount+=300;return false}return false}
function r249(o,s){if(o.date.slice(5)==="03-09"){s.discount+=1000;return false}return false}
function r250(o,s){if(o.coupon==="VY7TBK"){s.fees+=1000;return false}return false}
function r251(o,s){if(o.lines.length===1&&o.date.slice(5)==="05-30"){s.fees+=1000;return false}return false}
function r252(o,s){if(o.lines.some(l=>l.sku.startsWith("TSA-"))){s.discount+=500;return false}return false}
function r253(o,s){if(o.lines.length===4&&o.id.endsWith("AAH")){s.fees+=495;return false}return false}
function r254(o,s){if(o.date.slice(5)==="02-20"&&o.tier==="silver"){s.shipping+=199;return false}return false}
function r256(o,s){if(o.lines.length===4&&o.coupon==="P9JTFZPB"){s.shipping+=299;return false}return false}
function r257(o,s){if(o.lines.some(l=>l.sku.startsWith("EHX-"))&&o.tier==="gold"){s.fees+=150;return false}return false}
function r258(o,s){if(o.coupon==="M6WVA"){s.discount+=Math.trunc((s.subtotal-s.discount)*250/10000);return false}return false}
function r259(o,s){if(day(o)===2&&o.coupon==="JNCHN"){s.discount+=2500;return false}return false}
function r260(o,s){if(o.id.endsWith("MUE")&&qty(o)>=30){s.fees+=495;return false}return false}
function r261(o,s){if(o.id.endsWith("TQ")){s.taxBp+=250;return false}return false}
function r262(o,s){if(o.lines.some(l=>l.sku.startsWith("HQG-"))&&s.subtotal>=250000){s.discount+=Math.trunc((s.subtotal-s.discount)*1500/10000);return false}return false}
function r263(o,s){if(o.coupon==="LJKEGVWB"){s.shipping+=299;return false}return false}
function r264(o,s){if(["US", "BR", "DE"].includes(o.country)&&o.date.slice(5)==="02-05"){s.taxBp+=550;return false}return false}
function r265(o,s){if(o.lines.some(l=>l.sku.startsWith("ZLJ-"))){s.fees+=495;return false}return false}
function r266(o,s){if(o.lines.length===2&&o.id.endsWith("XVF")){s.taxBp+=50;return false}return false}
function r267(o,s){if(s.subtotal>=50000&&o.date.slice(5)==="04-23"){s.shipping+=299;return false}return false}
function r268(o,s){if(o.tier==="gold"&&o.lines.some(l=>l.sku.startsWith("DHF-"))){s.discount+=1000;return false}return false}
function r269(o,s){if(o.id.endsWith("TNJ")){s.shipping+=299;return false}return false}
function r270(o,s){if(["LI", "MX", "AU"].includes(o.country)&&o.id.endsWith("XP")){s.fees+=150;return false}return false}
function r271(o,s){if(o.coupon==="HE9CSE"){s.discount+=500;return false}return false}
function r272(o,s){if(o.date.slice(5)==="01-22"&&o.tier==="silver"){s.shipping+=199;return false}return false}
function r273(o,s){if(o.id.endsWith("SR")){s.discount+=Math.trunc((s.subtotal-s.discount)*1500/10000);return false}return false}
function r274(o,s){if(o.lines.some(l=>l.sku.startsWith("ASG-"))){s.taxBp+=250;return false}return false}
function r275(o,s){if(o.coupon==="KK3EW2A"){s.taxBp+=250;return false}return false}
function r276(o,s){if(o.coupon==="VNAZCM"&&o.lines.length===3){s.fees+=150;return false}return false}
function r277(o,s){if(o.id.endsWith("TDQ")){s.taxBp+=550;return false}return false}
function r278(o,s){if(["GB", "LI"].includes(o.country)&&o.id.endsWith("DTB")){s.discount+=Math.trunc((s.subtotal-s.discount)*1500/10000);return false}return false}
function r279(o,s){if(day(o)===5&&o.coupon==="YPGP6NY"){s.taxBp+=250;return false}return false}
function r280(o,s){if(o.lines.some(l=>l.sku.startsWith("RJU-"))&&s.subtotal>=50000){s.taxBp+=250;return false}return false}
function r281(o,s){if(o.lines.some(l=>l.sku.startsWith("TDN-"))){s.shipping+=199;return false}return false}
function r282(o,s){if(day(o)===1&&o.coupon==="BTMU98M"){s.shipping+=299;return false}return false}
function r283(o,s){if(o.date.slice(5)==="05-07"&&qty(o)>=10){s.taxBp+=250;return false}return false}
function r284(o,s){if(qty(o)>=20&&o.date.slice(5)==="01-04"){s.discount+=Math.trunc((s.subtotal-s.discount)*500/10000);return false}return false}
function r285(o,s){if(o.date.slice(5)==="07-11"&&s.subtotal>=250000){s.taxBp+=250;return false}return false}
function r286(o,s){if(o.date.slice(5)==="08-15"&&s.subtotal>=100000){s.discount+=2500;return false}return false}
function r287(o,s){if(o.coupon==="YDKT8"){s.discount+=Math.trunc((s.subtotal-s.discount)*1000/10000);return false}return false}
function r288(o,s){if(o.coupon==="UG3NP"&&qty(o)>=50){s.shipping+=199;return false}return false}
function r289(o,s){if(o.id.endsWith("ER")){s.shipping+=1499;return false}return false}
function r290(o,s){if(o.lines.some(l=>l.sku.startsWith("BTB-"))){s.discount+=Math.trunc((s.subtotal-s.discount)*1000/10000);return false}return false}
function r291(o,s){if(o.id.endsWith("QBW")){s.fees+=150;return false}return false}
function r292(o,s){if(qty(o)>=10&&o.coupon==="PT3FG3B"){s.shipping+=1499;return false}return false}
function r293(o,s){if(o.coupon==="KU5Z4WB"){s.discount+=300;return false}return false}
function r294(o,s){if(o.lines.some(l=>l.sku.startsWith("PRV-"))){s.discount+=Math.trunc((s.subtotal-s.discount)*500/10000);return false}return false}
function r295(o,s){if(o.date.slice(5)==="11-15"&&["BR", "NO", "LI"].includes(o.country)){s.shipping+=1499;return false}return false}
function r296(o,s){if(o.id.endsWith("NA")){s.shipping+=1499;return false}return false}
function r297(o,s){if(o.lines.some(l=>l.sku.startsWith("HAW-"))){s.taxBp+=550;return false}return false}
function r298(o,s){if(o.id.endsWith("NCP")){s.shipping+=299;return false}return false}
function r299(o,s){if(o.lines.some(l=>l.sku.startsWith("LLW-"))){s.shipping+=199;return false}return false}
function r300(o,s){if(qty(o)>=50&&o.coupon==="YW5456H5"){s.discount+=2500;return false}return false}
function r301(o,s){if(qty(o)>=20&&o.lines.some(l=>l.sku.startsWith("QBD-"))){s.discount+=1000;return false}return false}
function r302(o,s){if(o.id.endsWith("DNE")&&day(o)===6){s.fees+=150;return false}return false}
function r303(o,s){if(o.coupon==="FT2L6E"&&s.subtotal>=20000){s.taxBp+=250;return false}return false}
function r304(o,s){if(o.lines.some(l=>l.sku.startsWith("SNG-"))){s.taxBp+=250;return false}return false}
function r305(o,s){if(o.lines.some(l=>l.sku.startsWith("QPM-"))){s.fees+=495;return false}return false}
function r306(o,s){if(o.id.endsWith("BWD")){s.discount+=300;return false}return false}
function r307(o,s){if(o.coupon==="M64XF"&&qty(o)>=50){s.shipping+=1499;return false}return false}
const RULES=[r000,r001,r002,r003,r004,r005,r006,r007,r008,r009,r010,r011,r012,r013,r014,r015,r016,r017,r018,r019,r020,r021,r022,r023,r024,r025,r026,r027,r028,r029,r030,r031,r032,r033,r034,r035,r038,r040,r041,r042,r043,r044,r045,r046,r047,r048,r049,r050,r051,r052,r053,r054,r055,r056,r057,r058,r059,r060,r061,r062,r063,r064,r065,r066,r067,r068,r069,r070,r071,r072,r073,r074,r075,r076,r077,r078,r079,r080,r081,r082,r083,r084,r085,r086,r087,r088,r089,r090,r091,r092,r093,r094,r095,r096,r097,r098,r099,r100,r101,r102,r103,r104,r105,r106,r107,r108,r109,r110,r111,r112,r113,r114,r115,r116,r117,r118,r119,r120,r121,r122,r123,r124,r125,r126,r127,r128,r129,r130,r131,r132,r133,r134,r135,r136,r137,r138,r139,r140,r141,r142,r143,r144,r145,r146,r147,r148,r149,r150,r151,r152,r153,r154,r155,r156,r157,r158,r159,r160,r161,r162,r163,r164,r165,r166,r167,r168,r169,r170,r171,r172,r173,r174,r175,r176,r177,r178,r179,r180,r181,r182,r183,r185,r186,r187,r188,r189,r190,r192,r193,r194,r196,r197,r198,r199,r200,r201,r202,r203,r204,r205,r206,r207,r208,r209,r210,r211,r212,r213,r214,r216,r217,r218,r219,r220,r221,r222,r223,r224,r225,r226,r227,r228,r229,r230,r231,r232,r233,r234,r235,r236,r237,r238,r239,r240,r241,r242,r243,r244,r245,r246,r247,r248,r249,r250,r251,r252,r253,r254,r256,r257,r258,r259,r260,r261,r262,r263,r264,r265,r266,r267,r268,r269,r270,r271,r272,r273,r274,r275,r276,r277,r278,r279,r280,r281,r282,r283,r284,r285,r286,r287,r288,r289,r290,r291,r292,r293,r294,r295,r296,r297,r298,r299,r300,r301,r302,r303,r304,r305,r306,r307];
function price(o){const s={subtotal:o.lines.reduce((a,l)=>a+l.qty*l.unit_cents,0),discount:0,shipping:0,fees:0,taxBp:TAX[o.country]||0};s.shipping=s.subtotal<5000?799:0;for(const r of RULES){if(r(o,s))break}if(s.discount>s.subtotal)s.discount=s.subtotal;const taxable=s.subtotal-s.discount,tax=Math.trunc(taxable*s.taxBp/10000);return{subtotal:s.subtotal,discount:s.discount,shipping:s.shipping,fees:s.fees,tax,total:taxable+s.shipping+s.fees+tax}}
module.exports={price};