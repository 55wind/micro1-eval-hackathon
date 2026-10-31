// Generated from the rule spec. Ground truth for the eval; never shown to the agent.
const IN: usize = 32768; // past the static data (rule constants)
const OUT: usize = 36864;
const WD: StaticArray<i32> = [0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4];
let subtotal: i64 = 0, discount: i64 = 0, shipping: i64 = 0, fees: i64 = 0, taxBp: i64 = 0, qty: i64 = 0;
let wday: i32 = 0;

export function input(): usize { return IN; }
export function output(): usize { return OUT; }

function eqAt(p: usize, n: i32, q: usize, m: i32): bool {
  if (n != m) return false;
  for (let i = 0; i < n; i++) if (load<u8>(p + <usize>i) != load<u8>(q + <usize>i)) return false;
  return true;
}
function coupon(q: usize, m: i32): bool { return eqAt(IN + 42, <i32>load<u8>(IN + 41), q, m); }
function idEnds(q: usize, m: i32): bool {
  const n = <i32>load<u8>(IN + 8);
  return n >= m && eqAt(IN + 9 + <usize>(n - m), m, q, m);
}
function skuStarts(q: usize, m: i32): bool {
  const k = <i32>load<u8>(IN + 3);
  for (let i = 0; i < k; i++) {
    const at = IN + 80 + <usize>(i * 32);
    const n = <i32>load<u8>(at);
    if (n >= m && eqAt(at + 1, m, q, m)) return true;
  }
  return false;
}
function cty(): u32 { return <u32>load<u8>(IN) | (<u32>load<u8>(IN + 1) << 8); }
function taxFor(c: u32): i64 {
  switch (c) {
    case 21333: return 725;
    case 16707: return 1300;
    case 16967: return 2000;
    case 17732: return 1900;
    case 21062: return 2000;
    case 19534: return 2100;
    case 17747: return 2500;
    case 20302: return 2500;
    case 18499: return 810;
    case 18764: return 810;
    case 20554: return 1000;
    case 21067: return 1000;
    case 21825: return 1000;
    case 23118: return 1500;
    case 21058: return 1700;
    case 22605: return 1600;
    default: return 0;
  }
}
function r000(): void { if (coupon(memory.data<u8>([0x33, 0x44, 0x43, 0x44, 0x51]), 5) && load<u8>(IN + 3) == 2) { taxBp += 250; } }
function r001(): void { if (coupon(memory.data<u8>([0x41, 0x59, 0x42, 0x39, 0x32, 0x47]), 6) && load<u8>(IN + 3) == 1) { discount += 500; } }
function r002(): void { if (load<u8>(IN + 6) == 6 && load<u8>(IN + 7) == 15) { discount += 500; } }
function r003(): void { if (subtotal >= 20000 && skuStarts(memory.data<u8>([0x4b, 0x4c, 0x48, 0x2d]), 4)) { fees += 495; } }
function r004(): void { if (idEnds(memory.data<u8>([0x57, 0x52, 0x46]), 3) && subtotal >= 20000) { discount += 2500; } }
function r005(): void { if (skuStarts(memory.data<u8>([0x55, 0x57, 0x5a, 0x2d]), 4)) { discount += (subtotal - discount) * 250 / 10000; } }
function r006(): void { if (subtotal >= 50000 && idEnds(memory.data<u8>([0x55, 0x52]), 2)) { taxBp += 50; } }
function r007(): void { if (wday == 2 && idEnds(memory.data<u8>([0x4e, 0x53, 0x59]), 3)) { discount += (subtotal - discount) * 500 / 10000; } }
function r008(): void { if (load<u8>(IN + 6) == 6 && load<u8>(IN + 7) == 4) { shipping += 199; } }
function r009(): void { if (load<u8>(IN + 6) == 6 && load<u8>(IN + 7) == 25) { fees += 495; } }
function r010(): void { if (idEnds(memory.data<u8>([0x4e, 0x58]), 2) && load<u8>(IN + 2) == 3) { discount += 2500; } }
function r011(): void { if (coupon(memory.data<u8>([0x4c, 0x46, 0x38, 0x4c, 0x45]), 5)) { shipping += 299; } }
function r013(): void { if (subtotal >= 50000 && coupon(memory.data<u8>([0x57, 0x4c, 0x43, 0x37, 0x39, 0x53, 0x35, 0x37]), 8)) { discount += (subtotal - discount) * 250 / 10000; } }
function r014(): void { if (coupon(memory.data<u8>([0x4e, 0x43, 0x33, 0x43, 0x41, 0x37, 0x45, 0x4b]), 8)) { fees += 1000; } }
function r017(): void { if (skuStarts(memory.data<u8>([0x57, 0x41, 0x46, 0x2d]), 4) && load<u8>(IN + 3) == 1) { fees += 495; } }
function r018(): void { if (idEnds(memory.data<u8>([0x52, 0x4a]), 2)) { fees += 495; } }
function r019(): void { if (wday == 4 && coupon(memory.data<u8>([0x43, 0x57, 0x56, 0x43, 0x4c, 0x4c, 0x5a]), 7)) { fees += 495; } }
function r020(): void { if (coupon(memory.data<u8>([0x4c, 0x45, 0x55, 0x4b, 0x38]), 5) && subtotal >= 250000) { taxBp += 250; } }
function r021(): void { if (skuStarts(memory.data<u8>([0x4e, 0x59, 0x51, 0x2d]), 4) && load<u8>(IN + 2) == 3) { discount += 300; } }
function r022(): void { if (qty >= 30 && idEnds(memory.data<u8>([0x4c, 0x52, 0x59]), 3)) { discount += 300; } }
function r023(): void { if (coupon(memory.data<u8>([0x58, 0x4c, 0x44, 0x33, 0x57, 0x59]), 6)) { shipping += 299; } }
function r024(): void { if (coupon(memory.data<u8>([0x43, 0x52, 0x4b, 0x55, 0x50, 0x43, 0x58]), 7)) { shipping += 299; } }
function r025(): void { if ((cty() == 20302 || cty() == 21058) && load<u8>(IN + 6) == 8 && load<u8>(IN + 7) == 8) { fees += 150; } }
function r027(): void { if (load<u8>(IN + 2) == 2 && coupon(memory.data<u8>([0x56, 0x59, 0x4d, 0x44, 0x51, 0x44, 0x4a, 0x58]), 8)) { shipping += 1499; } }
function r028(): void { if (skuStarts(memory.data<u8>([0x50, 0x48, 0x4c, 0x2d]), 4) && load<u8>(IN + 2) == 2) { taxBp += 50; } }
function r029(): void { if (skuStarts(memory.data<u8>([0x42, 0x52, 0x4d, 0x2d]), 4) && qty >= 10) { fees += 150; } }
function r030(): void { if (coupon(memory.data<u8>([0x5a, 0x46, 0x57, 0x4c, 0x35]), 5) && wday == 5) { shipping += 1499; } }
function r031(): void { if (load<u8>(IN + 2) == 1 && skuStarts(memory.data<u8>([0x5a, 0x50, 0x50, 0x2d]), 4)) { shipping += 299; } }
function r032(): void { if (skuStarts(memory.data<u8>([0x46, 0x45, 0x50, 0x2d]), 4)) { discount += 500; } }
function r033(): void { if (subtotal >= 250000 && load<u8>(IN + 6) == 5 && load<u8>(IN + 7) == 10) { fees += 1000; } }
function r034(): void { if (skuStarts(memory.data<u8>([0x55, 0x4e, 0x53, 0x2d]), 4)) { fees += 495; } }
function r035(): void { if ((cty() == 23118) && idEnds(memory.data<u8>([0x5a, 0x58]), 2)) { taxBp += 50; } }
function r036(): void { if ((cty() == 17747 || cty() == 21058 || cty() == 20554) && load<u8>(IN + 6) == 3 && load<u8>(IN + 7) == 9) { discount += (subtotal - discount) * 500 / 10000; } }
function r037(): void { if (coupon(memory.data<u8>([0x33, 0x53, 0x4d, 0x32, 0x48, 0x37]), 6) && qty >= 20) { discount += (subtotal - discount) * 250 / 10000; } }
function r038(): void { if (load<u8>(IN + 3) == 2 && coupon(memory.data<u8>([0x47, 0x4e, 0x4e, 0x42, 0x33, 0x38, 0x45, 0x37]), 8)) { fees += 495; } }
function r040(): void { if (skuStarts(memory.data<u8>([0x4c, 0x54, 0x54, 0x2d]), 4) && wday == 5) { discount += (subtotal - discount) * 1000 / 10000; } }
function r041(): void { if (wday == 2 && coupon(memory.data<u8>([0x59, 0x33, 0x34, 0x54, 0x52, 0x59, 0x4c]), 7)) { taxBp += 250; } }
function r042(): void { if (idEnds(memory.data<u8>([0x47, 0x51, 0x4c]), 3)) { discount += 1000; } }
function r043(): void { if (idEnds(memory.data<u8>([0x45, 0x4a, 0x53]), 3) && load<u8>(IN + 3) == 1) { discount += (subtotal - discount) * 500 / 10000; } }
function r044(): void { if (load<u8>(IN + 2) == 3 && coupon(memory.data<u8>([0x46, 0x54, 0x41, 0x4d, 0x47, 0x59]), 6)) { fees += 1000; } }
function r045(): void { if (load<u8>(IN + 6) == 9 && load<u8>(IN + 7) == 18) { taxBp += 250; } }
function r046(): void { if (coupon(memory.data<u8>([0x4c, 0x58, 0x4c, 0x35, 0x46, 0x41, 0x59, 0x55]), 8) && load<u8>(IN + 3) == 1) { taxBp += 550; } }
function r047(): void { if (idEnds(memory.data<u8>([0x52, 0x57, 0x47]), 3)) { discount += 300; } }
function r048(): void { if (load<u8>(IN + 6) == 3 && load<u8>(IN + 7) == 8) { discount += (subtotal - discount) * 500 / 10000; } }
function r049(): void { if (idEnds(memory.data<u8>([0x53, 0x59, 0x44]), 3) && subtotal >= 100000) { discount += (subtotal - discount) * 1000 / 10000; } }
function r050(): void { if (qty >= 30 && idEnds(memory.data<u8>([0x4b, 0x50]), 2)) { taxBp += 50; } }
function r051(): void { if (qty >= 30 && load<u8>(IN + 6) == 9 && load<u8>(IN + 7) == 3) { shipping += 299; } }
function r052(): void { if (load<u8>(IN + 3) == 2 && skuStarts(memory.data<u8>([0x58, 0x50, 0x4b, 0x2d]), 4)) { taxBp += 250; } }
function r053(): void { if (idEnds(memory.data<u8>([0x4a, 0x46]), 2)) { fees += 1000; } }
function r054(): void { if (coupon(memory.data<u8>([0x4d, 0x32, 0x47, 0x4b, 0x4b, 0x55, 0x4b, 0x4c]), 8)) { taxBp += 50; } }
function r055(): void { if (idEnds(memory.data<u8>([0x4a, 0x44]), 2) && (cty() == 20302 || cty() == 21067 || cty() == 21058)) { fees += 495; } }
function r056(): void { if (wday == 1 && skuStarts(memory.data<u8>([0x4c, 0x45, 0x4a, 0x2d]), 4)) { fees += 150; } }
function r057(): void { if (idEnds(memory.data<u8>([0x58, 0x50]), 2)) { discount += (subtotal - discount) * 1500 / 10000; } }
function r058(): void { if (load<u8>(IN + 2) == 1 && coupon(memory.data<u8>([0x54, 0x53, 0x44, 0x50, 0x38, 0x51, 0x4b, 0x4e]), 8)) { discount += (subtotal - discount) * 1000 / 10000; } }
function r059(): void { if (coupon(memory.data<u8>([0x45, 0x39, 0x4a, 0x35, 0x4a, 0x52]), 6) && qty >= 30) { fees += 150; } }
function r060(): void { if (qty >= 10 && load<u8>(IN + 6) == 11 && load<u8>(IN + 7) == 19) { shipping += 1499; } }
function r061(): void { if (skuStarts(memory.data<u8>([0x59, 0x42, 0x51, 0x2d]), 4) && wday == 4) { taxBp += 250; } }
function r062(): void { if (idEnds(memory.data<u8>([0x45, 0x48]), 2) && load<u8>(IN + 2) == 1) { discount += (subtotal - discount) * 500 / 10000; } }
function r063(): void { if (skuStarts(memory.data<u8>([0x57, 0x42, 0x4a, 0x2d]), 4) && qty >= 10) { shipping += 1499; } }
function r064(): void { if (load<u8>(IN + 6) == 3 && load<u8>(IN + 7) == 27 && subtotal >= 250000) { fees += 495; } }
function r065(): void { if (qty >= 10 && idEnds(memory.data<u8>([0x58, 0x4e]), 2)) { shipping += 1499; } }
function r066(): void { if (coupon(memory.data<u8>([0x44, 0x34, 0x56, 0x35, 0x4d, 0x4a, 0x44]), 7) && wday == 1) { discount += (subtotal - discount) * 250 / 10000; } }
function r067(): void { if (coupon(memory.data<u8>([0x51, 0x41, 0x52, 0x45, 0x46, 0x47, 0x46]), 7) && subtotal >= 50000) { taxBp += 50; } }
function r068(): void { if (load<u8>(IN + 2) == 1 && coupon(memory.data<u8>([0x4d, 0x4b, 0x44, 0x58, 0x56, 0x35]), 6)) { discount += 1000; } }
function r069(): void { if (load<u8>(IN + 6) == 8 && load<u8>(IN + 7) == 24) { taxBp += 50; } }
function r070(): void { if (idEnds(memory.data<u8>([0x44, 0x44]), 2) && wday == 2) { shipping += 1499; } }
function r071(): void { if (idEnds(memory.data<u8>([0x51, 0x4d]), 2) && wday == 0) { discount += (subtotal - discount) * 250 / 10000; } }
function r073(): void { if (load<u8>(IN + 3) == 3 && idEnds(memory.data<u8>([0x5a, 0x4c, 0x50]), 3)) { shipping += 299; } }
function r074(): void { if (coupon(memory.data<u8>([0x46, 0x34, 0x53, 0x55, 0x48]), 5) && qty >= 30) { taxBp += 50; } }
function r075(): void { if (coupon(memory.data<u8>([0x39, 0x42, 0x51, 0x4a, 0x43]), 5)) { taxBp += 250; } }
function r077(): void { if (skuStarts(memory.data<u8>([0x54, 0x54, 0x43, 0x2d]), 4) && load<u8>(IN + 3) == 4) { discount += 1000; } }
function r078(): void { if (idEnds(memory.data<u8>([0x55, 0x51]), 2) && subtotal >= 20000) { discount += (subtotal - discount) * 1500 / 10000; } }
function r079(): void { if (load<u8>(IN + 6) == 9 && load<u8>(IN + 7) == 9 && subtotal >= 250000) { discount += (subtotal - discount) * 1000 / 10000; } }
function r080(): void { if (load<u8>(IN + 2) == 3 && idEnds(memory.data<u8>([0x45, 0x51]), 2)) { shipping += 299; } }
function r081(): void { if (skuStarts(memory.data<u8>([0x45, 0x48, 0x4e, 0x2d]), 4) && load<u8>(IN + 2) == 3) { taxBp += 250; } }
function r082(): void { if (load<u8>(IN + 6) == 2 && load<u8>(IN + 7) == 22) { taxBp += 550; } }
function r083(): void { if (skuStarts(memory.data<u8>([0x4e, 0x4a, 0x41, 0x2d]), 4) && wday == 0) { fees += 150; } }
function r084(): void { if (load<u8>(IN + 6) == 8 && load<u8>(IN + 7) == 13 && subtotal >= 20000) { taxBp += 250; } }
function r085(): void { if (coupon(memory.data<u8>([0x4c, 0x37, 0x4d, 0x4e, 0x51, 0x54]), 6)) { shipping += 299; } }
function r086(): void { if (load<u8>(IN + 3) == 1 && skuStarts(memory.data<u8>([0x53, 0x52, 0x4c, 0x2d]), 4)) { discount += (subtotal - discount) * 1000 / 10000; } }
function r087(): void { if (idEnds(memory.data<u8>([0x51, 0x56, 0x48]), 3)) { taxBp += 50; } }
function r088(): void { if (coupon(memory.data<u8>([0x4e, 0x38, 0x32, 0x39, 0x4c, 0x50]), 6) && load<u8>(IN + 2) == 1) { discount += 300; } }
function r089(): void { if (idEnds(memory.data<u8>([0x51, 0x4b]), 2)) { discount += 1000; } }
function r090(): void { if (qty >= 20 && load<u8>(IN + 6) == 7 && load<u8>(IN + 7) == 21) { taxBp += 50; } }
function r091(): void { if (coupon(memory.data<u8>([0x56, 0x55, 0x59, 0x4c, 0x38, 0x53, 0x4e]), 7) && subtotal >= 100000) { shipping += 1499; } }
function r092(): void { if (load<u8>(IN + 6) == 6 && load<u8>(IN + 7) == 17) { discount += 1000; } }
function r093(): void { if (skuStarts(memory.data<u8>([0x4a, 0x43, 0x43, 0x2d]), 4)) { discount += 300; } }
function r094(): void { if (idEnds(memory.data<u8>([0x59, 0x51, 0x59]), 3) && subtotal >= 100000) { discount += (subtotal - discount) * 500 / 10000; } }
function r095(): void { if (skuStarts(memory.data<u8>([0x4b, 0x4b, 0x41, 0x2d]), 4) && wday == 1) { shipping += 299; } }
function r096(): void { if (idEnds(memory.data<u8>([0x47, 0x45, 0x4e]), 3)) { fees += 495; } }
function r097(): void { if (load<u8>(IN + 6) == 3 && load<u8>(IN + 7) == 23) { taxBp += 250; } }
function r098(): void { if (skuStarts(memory.data<u8>([0x50, 0x53, 0x4b, 0x2d]), 4) && load<u8>(IN + 3) == 3) { discount += (subtotal - discount) * 1000 / 10000; } }
function r099(): void { if (wday == 6 && coupon(memory.data<u8>([0x4c, 0x34, 0x45, 0x42, 0x33, 0x47]), 6)) { shipping += 199; } }
function r100(): void { if (load<u8>(IN + 2) == 1 && coupon(memory.data<u8>([0x37, 0x39, 0x38, 0x4b, 0x4e]), 5)) { taxBp += 550; } }
function r101(): void { if (load<u8>(IN + 2) == 1 && load<u8>(IN + 6) == 5 && load<u8>(IN + 7) == 14) { discount += (subtotal - discount) * 1000 / 10000; } }
function r102(): void { if (skuStarts(memory.data<u8>([0x59, 0x47, 0x5a, 0x2d]), 4) && qty >= 50) { discount += (subtotal - discount) * 250 / 10000; } }
function r103(): void { if (idEnds(memory.data<u8>([0x5a, 0x4d, 0x41]), 3) && load<u8>(IN + 2) == 2) { taxBp += 50; } }
function r104(): void { if (idEnds(memory.data<u8>([0x59, 0x52, 0x57]), 3)) { discount += (subtotal - discount) * 250 / 10000; } }
function r105(): void { if (skuStarts(memory.data<u8>([0x56, 0x42, 0x48, 0x2d]), 4)) { discount += 500; } }
function r106(): void { if (load<u8>(IN + 3) == 4 && idEnds(memory.data<u8>([0x41, 0x45]), 2)) { shipping += 299; } }
function r107(): void { if (subtotal >= 50000 && idEnds(memory.data<u8>([0x4e, 0x45, 0x42]), 3)) { discount += 300; } }
function r108(): void { if (skuStarts(memory.data<u8>([0x52, 0x41, 0x51, 0x2d]), 4)) { taxBp += 50; } }
function r109(): void { if (coupon(memory.data<u8>([0x4a, 0x59, 0x54, 0x39, 0x51, 0x4a, 0x43]), 7)) { discount += 1000; } }
function r110(): void { if (load<u8>(IN + 2) == 3 && skuStarts(memory.data<u8>([0x55, 0x5a, 0x42, 0x2d]), 4)) { taxBp += 50; } }
function r111(): void { if (load<u8>(IN + 2) == 3 && skuStarts(memory.data<u8>([0x41, 0x52, 0x4e, 0x2d]), 4)) { fees += 150; } }
function r112(): void { if (coupon(memory.data<u8>([0x54, 0x4a, 0x47, 0x54, 0x43]), 5)) { fees += 150; } }
function r113(): void { if (load<u8>(IN + 2) == 2 && idEnds(memory.data<u8>([0x5a, 0x58, 0x4e]), 3)) { fees += 1000; } }
function r114(): void { if (wday == 0 && coupon(memory.data<u8>([0x37, 0x4a, 0x4b, 0x4a, 0x54, 0x46, 0x38, 0x38]), 8)) { shipping += 1499; } }
function r115(): void { if (coupon(memory.data<u8>([0x48, 0x57, 0x33, 0x46, 0x58, 0x45, 0x46]), 7) && qty >= 30) { fees += 495; } }
function r116(): void { if (load<u8>(IN + 6) == 3 && load<u8>(IN + 7) == 28) { discount += 300; } }
function r117(): void { if ((cty() == 21333 || cty() == 19534) && coupon(memory.data<u8>([0x4a, 0x4a, 0x37, 0x42, 0x55, 0x47, 0x32, 0x58]), 8)) { shipping += 199; } }
function r118(): void { if (idEnds(memory.data<u8>([0x56, 0x56, 0x4d]), 3) && qty >= 50) { discount += 500; } }
function r119(): void { if ((cty() == 22605) && load<u8>(IN + 6) == 7 && load<u8>(IN + 7) == 4) { shipping += 299; } }
function r120(): void { if (load<u8>(IN + 2) == 1 && skuStarts(memory.data<u8>([0x41, 0x44, 0x58, 0x2d]), 4)) { discount += (subtotal - discount) * 500 / 10000; } }
function r121(): void { if (load<u8>(IN + 6) == 6 && load<u8>(IN + 7) == 19 && subtotal >= 50000) { discount += 1000; } }
function r122(): void { if (load<u8>(IN + 2) == 3 && load<u8>(IN + 6) == 9 && load<u8>(IN + 7) == 5) { shipping += 299; } }
function r123(): void { if (load<u8>(IN + 3) == 1 && load<u8>(IN + 6) == 12 && load<u8>(IN + 7) == 6) { fees += 1000; } }
function r124(): void { if (load<u8>(IN + 3) == 1 && skuStarts(memory.data<u8>([0x50, 0x57, 0x51, 0x2d]), 4)) { discount += 300; } }
function r125(): void { if (skuStarts(memory.data<u8>([0x57, 0x55, 0x57, 0x2d]), 4)) { discount += 500; } }
function r126(): void { if ((cty() == 21067 || cty() == 22605 || cty() == 21062) && coupon(memory.data<u8>([0x37, 0x52, 0x4d, 0x4c, 0x55]), 5)) { discount += (subtotal - discount) * 250 / 10000; } }
function r127(): void { if (load<u8>(IN + 2) == 2 && load<u8>(IN + 6) == 9 && load<u8>(IN + 7) == 4) { taxBp += 250; } }
function r128(): void { if ((cty() == 16707 || cty() == 19534) && idEnds(memory.data<u8>([0x4b, 0x57, 0x42]), 3)) { discount += (subtotal - discount) * 250 / 10000; } }
function r129(): void { if (coupon(memory.data<u8>([0x44, 0x44, 0x4b, 0x51, 0x5a]), 5)) { discount += 2500; } }
function r130(): void { if (idEnds(memory.data<u8>([0x47, 0x42]), 2)) { fees += 150; } }
function r131(): void { if (load<u8>(IN + 2) == 1 && load<u8>(IN + 6) == 7 && load<u8>(IN + 7) == 31) { taxBp += 250; } }
function r132(): void { if (subtotal >= 50000 && coupon(memory.data<u8>([0x50, 0x52, 0x4b, 0x57, 0x41]), 5)) { fees += 1000; } }
function r133(): void { if (subtotal >= 250000 && load<u8>(IN + 6) == 4 && load<u8>(IN + 7) == 29) { taxBp += 250; } }
function r134(): void { if (idEnds(memory.data<u8>([0x55, 0x4e]), 2) && wday == 5) { discount += 500; } }
function r135(): void { if (qty >= 30 && idEnds(memory.data<u8>([0x59, 0x4e]), 2)) { discount += (subtotal - discount) * 500 / 10000; } }
function r136(): void { if (load<u8>(IN + 6) == 9 && load<u8>(IN + 7) == 11 && qty >= 20) { discount += 2500; } }
function r137(): void { if (subtotal >= 50000 && load<u8>(IN + 6) == 4 && load<u8>(IN + 7) == 12) { taxBp += 250; } }
function r138(): void { if (idEnds(memory.data<u8>([0x4a, 0x4e]), 2)) { discount += (subtotal - discount) * 250 / 10000; } }
function r139(): void { if (coupon(memory.data<u8>([0x46, 0x59, 0x56, 0x4a, 0x52, 0x4c]), 6) && qty >= 30) { discount += 500; } }
function r140(): void { if (subtotal >= 250000 && load<u8>(IN + 6) == 11 && load<u8>(IN + 7) == 29) { discount += 2500; } }
function r141(): void { if (subtotal >= 100000 && load<u8>(IN + 6) == 9 && load<u8>(IN + 7) == 16) { discount += (subtotal - discount) * 250 / 10000; } }
function r142(): void { if (subtotal >= 20000 && load<u8>(IN + 6) == 2 && load<u8>(IN + 7) == 9) { shipping += 299; } }
function r143(): void { if (coupon(memory.data<u8>([0x48, 0x52, 0x50, 0x48, 0x46]), 5)) { discount += (subtotal - discount) * 250 / 10000; } }
function r144(): void { if (coupon(memory.data<u8>([0x44, 0x4e, 0x35, 0x4c, 0x44, 0x32, 0x55]), 7) && (cty() == 18764 || cty() == 21058 || cty() == 21067)) { shipping += 199; } }
function r145(): void { if (load<u8>(IN + 6) == 12 && load<u8>(IN + 7) == 29) { discount += (subtotal - discount) * 250 / 10000; } }
function r146(): void { if (idEnds(memory.data<u8>([0x54, 0x52]), 2)) { taxBp += 250; } }
function r147(): void { if ((cty() == 17747 || cty() == 16967) && load<u8>(IN + 6) == 5 && load<u8>(IN + 7) == 16) { taxBp += 50; } }
function r148(): void { if (load<u8>(IN + 6) == 6 && load<u8>(IN + 7) == 9) { taxBp += 50; } }
function r149(): void { if (skuStarts(memory.data<u8>([0x4d, 0x51, 0x4c, 0x2d]), 4)) { shipping += 199; } }
function r150(): void { if (idEnds(memory.data<u8>([0x45, 0x5a]), 2)) { fees += 495; } }
function r152(): void { if (skuStarts(memory.data<u8>([0x50, 0x58, 0x47, 0x2d]), 4)) { shipping += 299; } }
function r153(): void { if (idEnds(memory.data<u8>([0x4b, 0x5a]), 2) && (cty() == 16967 || cty() == 21825 || cty() == 17747)) { discount += (subtotal - discount) * 1500 / 10000; } }
function r154(): void { if (load<u8>(IN + 6) == 7 && load<u8>(IN + 7) == 1) { fees += 150; } }
function r155(): void { if (idEnds(memory.data<u8>([0x4b, 0x41, 0x48]), 3) && qty >= 50) { shipping += 299; } }
function r156(): void { if (load<u8>(IN + 6) == 9 && load<u8>(IN + 7) == 22) { fees += 495; } }
function r157(): void { if (subtotal >= 250000 && coupon(memory.data<u8>([0x43, 0x48, 0x5a, 0x4a, 0x4d]), 5)) { fees += 495; } }
function r158(): void { if (subtotal >= 50000 && coupon(memory.data<u8>([0x35, 0x36, 0x41, 0x34, 0x57]), 5)) { shipping += 199; } }
function r159(): void { if (load<u8>(IN + 6) == 7 && load<u8>(IN + 7) == 18) { fees += 495; } }
function r160(): void { if (skuStarts(memory.data<u8>([0x4a, 0x47, 0x43, 0x2d]), 4)) { discount += (subtotal - discount) * 250 / 10000; } }
function r161(): void { if ((cty() == 17747 || cty() == 18499) && load<u8>(IN + 6) == 8 && load<u8>(IN + 7) == 1) { shipping += 299; } }
function r162(): void { if (subtotal >= 20000 && coupon(memory.data<u8>([0x57, 0x54, 0x43, 0x32, 0x59, 0x4a, 0x58]), 7)) { discount += 300; } }
function r163(): void { if (coupon(memory.data<u8>([0x4c, 0x4a, 0x35, 0x5a, 0x45]), 5) && wday == 6) { discount += (subtotal - discount) * 250 / 10000; } }
function r164(): void { if (idEnds(memory.data<u8>([0x47, 0x4b, 0x45]), 3) && wday == 2) { taxBp += 550; } }
function r165(): void { if (coupon(memory.data<u8>([0x50, 0x58, 0x51, 0x4e, 0x58, 0x36, 0x4d]), 7) && (cty() == 16967)) { fees += 1000; } }
function r166(): void { if (load<u8>(IN + 6) == 6 && load<u8>(IN + 7) == 11) { fees += 1000; } }
function r167(): void { if ((cty() == 22605 || cty() == 19534 || cty() == 16967) && coupon(memory.data<u8>([0x38, 0x41, 0x34, 0x45, 0x47, 0x54, 0x4b]), 7)) { discount += 500; } }
function r168(): void { if (skuStarts(memory.data<u8>([0x59, 0x50, 0x44, 0x2d]), 4) && load<u8>(IN + 2) == 1) { discount += (subtotal - discount) * 250 / 10000; } }
function r169(): void { if (idEnds(memory.data<u8>([0x52, 0x5a, 0x56]), 3) && load<u8>(IN + 3) == 1) { shipping += 299; } }
function r170(): void { if (load<u8>(IN + 2) == 2 && skuStarts(memory.data<u8>([0x45, 0x44, 0x45, 0x2d]), 4)) { discount += 2500; } }
function r171(): void { if (coupon(memory.data<u8>([0x54, 0x4b, 0x53, 0x33, 0x44, 0x58, 0x53, 0x4a]), 8)) { shipping += 1499; } }
function r172(): void { if (idEnds(memory.data<u8>([0x55, 0x57]), 2)) { shipping += 199; } }
function r173(): void { if (idEnds(memory.data<u8>([0x54, 0x4c]), 2) && wday == 0) { fees += 495; } }
function r174(): void { if (load<u8>(IN + 3) == 1 && idEnds(memory.data<u8>([0x48, 0x41, 0x44]), 3)) { fees += 495; } }
function r175(): void { if (skuStarts(memory.data<u8>([0x44, 0x4c, 0x55, 0x2d]), 4) && load<u8>(IN + 2) == 3) { fees += 150; } }
function r176(): void { if (qty >= 10 && coupon(memory.data<u8>([0x36, 0x36, 0x38, 0x4b, 0x54, 0x38, 0x43, 0x35]), 8)) { discount += (subtotal - discount) * 250 / 10000; } }
function r177(): void { if (load<u8>(IN + 6) == 4 && load<u8>(IN + 7) == 13 && (cty() == 21058 || cty() == 18499 || cty() == 21825)) { shipping += 199; } }
function r178(): void { if (load<u8>(IN + 6) == 2 && load<u8>(IN + 7) == 11) { taxBp += 50; } }
function r179(): void { if (load<u8>(IN + 6) == 2 && load<u8>(IN + 7) == 17 && (cty() == 18499 || cty() == 20302 || cty() == 21058)) { discount += (subtotal - discount) * 1000 / 10000; } }
function r180(): void { if (load<u8>(IN + 6) == 8 && load<u8>(IN + 7) == 2) { shipping += 1499; } }
function r181(): void { if (coupon(memory.data<u8>([0x56, 0x36, 0x4e, 0x59, 0x57]), 5) && subtotal >= 250000) { taxBp += 50; } }
function r182(): void { if (coupon(memory.data<u8>([0x54, 0x47, 0x55, 0x55, 0x35, 0x39]), 6) && (cty() == 21825)) { discount += 500; } }
function r183(): void { if (coupon(memory.data<u8>([0x42, 0x52, 0x38, 0x34, 0x43, 0x42]), 6)) { discount += (subtotal - discount) * 1500 / 10000; } }
function r184(): void { if (load<u8>(IN + 6) == 8 && load<u8>(IN + 7) == 29 && subtotal >= 50000) { discount += 1000; } }
function r185(): void { if (coupon(memory.data<u8>([0x43, 0x35, 0x50, 0x4e, 0x55, 0x32, 0x36, 0x45]), 8)) { fees += 1000; } }
function r186(): void { if (skuStarts(memory.data<u8>([0x44, 0x50, 0x50, 0x2d]), 4)) { taxBp += 250; } }
function r187(): void { if (load<u8>(IN + 3) == 2 && skuStarts(memory.data<u8>([0x45, 0x47, 0x53, 0x2d]), 4)) { fees += 1000; } }
function r188(): void { if (coupon(memory.data<u8>([0x4a, 0x36, 0x41, 0x4d, 0x37, 0x36, 0x35, 0x42]), 8) && (cty() == 16967 || cty() == 16707)) { discount += (subtotal - discount) * 1000 / 10000; } }
function r189(): void { if (coupon(memory.data<u8>([0x34, 0x33, 0x4a, 0x41, 0x58, 0x48]), 6)) { discount += 300; } }
function r190(): void { if (subtotal >= 20000 && coupon(memory.data<u8>([0x34, 0x32, 0x54, 0x39, 0x4b, 0x55, 0x57]), 7)) { discount += (subtotal - discount) * 1500 / 10000; } }
function r191(): void { if (idEnds(memory.data<u8>([0x56, 0x4c, 0x41]), 3)) { shipping += 1499; } }
function r192(): void { if (load<u8>(IN + 3) == 1 && coupon(memory.data<u8>([0x53, 0x45, 0x35, 0x43, 0x42]), 5)) { discount += 500; } }
function r193(): void { if (idEnds(memory.data<u8>([0x54, 0x4b]), 2)) { fees += 1000; } }
function r194(): void { if (idEnds(memory.data<u8>([0x5a, 0x51]), 2)) { taxBp += 50; } }
function r195(): void { if (load<u8>(IN + 2) == 1 && load<u8>(IN + 6) == 9 && load<u8>(IN + 7) == 1) { fees += 1000; } }
function r196(): void { if (load<u8>(IN + 6) == 7 && load<u8>(IN + 7) == 6) { discount += (subtotal - discount) * 250 / 10000; } }
function r197(): void { if (idEnds(memory.data<u8>([0x51, 0x4e, 0x4a]), 3) && (cty() == 16707)) { shipping += 299; } }
function r198(): void { if (load<u8>(IN + 6) == 3 && load<u8>(IN + 7) == 29) { taxBp += 50; } }
function r199(): void { if (coupon(memory.data<u8>([0x44, 0x51, 0x54, 0x59, 0x32, 0x48, 0x47]), 7) && (cty() == 16967 || cty() == 18764)) { discount += (subtotal - discount) * 500 / 10000; } }
function r200(): void { if (coupon(memory.data<u8>([0x55, 0x57, 0x4e, 0x47, 0x48, 0x4e, 0x32, 0x54]), 8)) { taxBp += 550; } }
function r201(): void { if (skuStarts(memory.data<u8>([0x4a, 0x43, 0x51, 0x2d]), 4)) { taxBp += 50; } }
function r202(): void { if (load<u8>(IN + 2) == 2 && idEnds(memory.data<u8>([0x58, 0x59]), 2)) { shipping += 299; } }
function r203(): void { if (qty >= 20 && idEnds(memory.data<u8>([0x59, 0x52]), 2)) { discount += (subtotal - discount) * 250 / 10000; } }
function r204(): void { if (coupon(memory.data<u8>([0x44, 0x56, 0x38, 0x44, 0x58, 0x41, 0x57, 0x59]), 8)) { fees += 150; } }
function r205(): void { if (subtotal >= 250000 && load<u8>(IN + 6) == 1 && load<u8>(IN + 7) == 27) { shipping += 1499; } }
function r206(): void { if (coupon(memory.data<u8>([0x45, 0x47, 0x4a, 0x45, 0x34, 0x41, 0x32, 0x34]), 8)) { discount += (subtotal - discount) * 1500 / 10000; } }
function r207(): void { if (subtotal >= 250000 && idEnds(memory.data<u8>([0x4e, 0x57]), 2)) { fees += 150; } }
function r208(): void { if (load<u8>(IN + 2) == 2 && coupon(memory.data<u8>([0x47, 0x42, 0x5a, 0x5a, 0x56]), 5)) { shipping += 299; } }
function r209(): void { if (skuStarts(memory.data<u8>([0x50, 0x4b, 0x4c, 0x2d]), 4) && subtotal >= 100000) { fees += 150; } }
function r210(): void { if (qty >= 10 && idEnds(memory.data<u8>([0x5a, 0x4d, 0x41]), 3)) { discount += 1000; } }
function r211(): void { if (idEnds(memory.data<u8>([0x52, 0x59, 0x58]), 3) && load<u8>(IN + 3) == 2) { shipping += 299; } }
function r212(): void { if (qty >= 30 && idEnds(memory.data<u8>([0x58, 0x51]), 2)) { discount += (subtotal - discount) * 1500 / 10000; } }
function r213(): void { if (load<u8>(IN + 6) == 11 && load<u8>(IN + 7) == 4) { taxBp += 550; } }
function r214(): void { if (idEnds(memory.data<u8>([0x4a, 0x4d]), 2)) { fees += 1000; } }
function r215(): void { if (load<u8>(IN + 6) == 5 && load<u8>(IN + 7) == 8 && qty >= 30) { fees += 1000; } }
function r216(): void { if (subtotal >= 100000 && coupon(memory.data<u8>([0x58, 0x34, 0x50, 0x4b, 0x55, 0x48, 0x53, 0x4a]), 8)) { shipping += 199; } }
function r217(): void { if (idEnds(memory.data<u8>([0x55, 0x58]), 2) && load<u8>(IN + 3) == 2) { fees += 495; } }
function r218(): void { if (coupon(memory.data<u8>([0x58, 0x51, 0x34, 0x4c, 0x50, 0x36]), 6)) { discount += 300; } }
function r219(): void { if (coupon(memory.data<u8>([0x57, 0x5a, 0x5a, 0x43, 0x38, 0x59, 0x43]), 7) && (cty() == 21067 || cty() == 20302)) { fees += 150; } }
function r220(): void { if (qty >= 30 && load<u8>(IN + 6) == 11 && load<u8>(IN + 7) == 9) { taxBp += 50; } }
function r221(): void { if (idEnds(memory.data<u8>([0x46, 0x41]), 2)) { taxBp += 550; } }
function r222(): void { if (idEnds(memory.data<u8>([0x4c, 0x42, 0x50]), 3)) { discount += (subtotal - discount) * 1000 / 10000; } }
function r223(): void { if (coupon(memory.data<u8>([0x45, 0x58, 0x36, 0x51, 0x52]), 5) && load<u8>(IN + 2) == 2) { fees += 495; } }
function r224(): void { if (coupon(memory.data<u8>([0x32, 0x5a, 0x53, 0x5a, 0x32, 0x56, 0x59, 0x48]), 8) && subtotal >= 250000) { discount += (subtotal - discount) * 1000 / 10000; } }
function r225(): void { if (load<u8>(IN + 6) == 8 && load<u8>(IN + 7) == 27) { fees += 150; } }
function r226(): void { if (subtotal >= 100000 && idEnds(memory.data<u8>([0x48, 0x53]), 2)) { discount += (subtotal - discount) * 500 / 10000; } }
function r227(): void { if ((cty() == 23118) && coupon(memory.data<u8>([0x33, 0x56, 0x46, 0x52, 0x46, 0x4c, 0x34]), 7)) { fees += 150; } }
function r228(): void { if (coupon(memory.data<u8>([0x38, 0x51, 0x5a, 0x4e, 0x53, 0x44, 0x4b, 0x56]), 8) && (cty() == 22605)) { fees += 495; } }
function r229(): void { if (load<u8>(IN + 6) == 9 && load<u8>(IN + 7) == 19) { taxBp += 50; } }
function r230(): void { if (load<u8>(IN + 6) == 10 && load<u8>(IN + 7) == 24) { discount += 1000; } }
function r231(): void { if (subtotal >= 100000 && load<u8>(IN + 6) == 10 && load<u8>(IN + 7) == 2) { discount += 300; } }
function r232(): void { if (coupon(memory.data<u8>([0x58, 0x45, 0x44, 0x44, 0x54]), 5)) { discount += (subtotal - discount) * 1500 / 10000; } }
function r233(): void { if (wday == 5 && coupon(memory.data<u8>([0x4a, 0x56, 0x4b, 0x47, 0x50, 0x4e, 0x39]), 7)) { shipping += 299; } }
function r234(): void { if (coupon(memory.data<u8>([0x51, 0x54, 0x44, 0x59, 0x41, 0x51, 0x56]), 7)) { shipping += 199; } }
function r235(): void { if (coupon(memory.data<u8>([0x56, 0x5a, 0x57, 0x37, 0x50]), 5) && load<u8>(IN + 3) == 2) { taxBp += 250; } }
function r236(): void { if ((cty() == 16967 || cty() == 16707 || cty() == 23118) && load<u8>(IN + 6) == 1 && load<u8>(IN + 7) == 10) { discount += 500; } }
function r237(): void { if (coupon(memory.data<u8>([0x5a, 0x5a, 0x51, 0x50, 0x57, 0x57]), 6)) { discount += 1000; } }
function r238(): void { if ((cty() == 21067 || cty() == 17747 || cty() == 18764) && skuStarts(memory.data<u8>([0x4c, 0x53, 0x41, 0x2d]), 4)) { shipping += 299; } }
function r239(): void { if (subtotal >= 250000 && coupon(memory.data<u8>([0x4e, 0x47, 0x34, 0x54, 0x39, 0x35, 0x54]), 7)) { discount += (subtotal - discount) * 1500 / 10000; } }
function r241(): void { if (idEnds(memory.data<u8>([0x55, 0x58, 0x41]), 3)) { shipping += 299; } }
function r242(): void { if (skuStarts(memory.data<u8>([0x51, 0x46, 0x41, 0x2d]), 4)) { discount += (subtotal - discount) * 1000 / 10000; } }
function r243(): void { if (coupon(memory.data<u8>([0x42, 0x45, 0x4d, 0x4c, 0x33]), 5)) { discount += (subtotal - discount) * 1500 / 10000; } }
function r244(): void { if (skuStarts(memory.data<u8>([0x5a, 0x43, 0x46, 0x2d]), 4)) { discount += (subtotal - discount) * 1500 / 10000; } }
function r245(): void { if (idEnds(memory.data<u8>([0x46, 0x46, 0x44]), 3)) { taxBp += 50; } }
function r246(): void { if (load<u8>(IN + 6) == 11 && load<u8>(IN + 7) == 25 && qty >= 30) { discount += 2500; } }
function r247(): void { if (load<u8>(IN + 2) == 3 && load<u8>(IN + 6) == 2 && load<u8>(IN + 7) == 10) { discount += (subtotal - discount) * 500 / 10000; } }
function r248(): void { if (wday == 5 && skuStarts(memory.data<u8>([0x4e, 0x58, 0x54, 0x2d]), 4)) { discount += (subtotal - discount) * 1000 / 10000; } }
function r249(): void { if (load<u8>(IN + 3) == 1 && load<u8>(IN + 6) == 6 && load<u8>(IN + 7) == 21) { shipping += 299; } }
function r250(): void { if ((cty() == 20554 || cty() == 21825) && skuStarts(memory.data<u8>([0x53, 0x4d, 0x47, 0x2d]), 4)) { discount += 2500; } }
function r251(): void { if (idEnds(memory.data<u8>([0x45, 0x46]), 2)) { discount += (subtotal - discount) * 1000 / 10000; } }
function r252(): void { if (idEnds(memory.data<u8>([0x55, 0x52, 0x58]), 3) && qty >= 20) { discount += (subtotal - discount) * 1000 / 10000; } }
function r253(): void { if (idEnds(memory.data<u8>([0x55, 0x4d]), 2)) { discount += 2500; } }
function r254(): void { if (coupon(memory.data<u8>([0x32, 0x5a, 0x47, 0x38, 0x4d, 0x36, 0x41, 0x52]), 8)) { shipping += 299; } }
function r255(): void { if (skuStarts(memory.data<u8>([0x48, 0x48, 0x42, 0x2d]), 4)) { discount += 2500; } }
function r256(): void { if (coupon(memory.data<u8>([0x48, 0x4a, 0x39, 0x33, 0x55]), 5)) { shipping += 299; } }
function r257(): void { if (idEnds(memory.data<u8>([0x4c, 0x54, 0x51]), 3) && load<u8>(IN + 2) == 3) { taxBp += 250; } }
function r258(): void { if (qty >= 20 && idEnds(memory.data<u8>([0x52, 0x57]), 2)) { discount += (subtotal - discount) * 1000 / 10000; } }
function r260(): void { if (coupon(memory.data<u8>([0x58, 0x39, 0x4d, 0x4d, 0x35, 0x54]), 6)) { taxBp += 550; } }
function r261(): void { if (idEnds(memory.data<u8>([0x55, 0x57, 0x56]), 3) && load<u8>(IN + 3) == 2) { taxBp += 50; } }
function r263(): void { if (coupon(memory.data<u8>([0x48, 0x36, 0x4a, 0x47, 0x46, 0x58]), 6)) { fees += 495; } }
function r264(): void { if (coupon(memory.data<u8>([0x37, 0x34, 0x50, 0x34, 0x5a]), 5) && qty >= 50) { fees += 150; } }
function r265(): void { if (wday == 2 && coupon(memory.data<u8>([0x35, 0x4a, 0x36, 0x45, 0x39, 0x4b]), 6)) { discount += (subtotal - discount) * 500 / 10000; } }
function r266(): void { if (load<u8>(IN + 6) == 3 && load<u8>(IN + 7) == 3) { discount += 300; } }
function r267(): void { if (qty >= 50 && coupon(memory.data<u8>([0x57, 0x48, 0x51, 0x4e, 0x48, 0x4c, 0x4a, 0x51]), 8)) { shipping += 1499; } }
function r268(): void { if (skuStarts(memory.data<u8>([0x4a, 0x43, 0x48, 0x2d]), 4)) { discount += (subtotal - discount) * 250 / 10000; } }
function r269(): void { if (load<u8>(IN + 2) == 3 && idEnds(memory.data<u8>([0x58, 0x5a]), 2)) { fees += 495; } }
function r270(): void { if (coupon(memory.data<u8>([0x4e, 0x58, 0x50, 0x56, 0x4b, 0x53, 0x34]), 7)) { shipping += 299; } }
function r271(): void { if (load<u8>(IN + 6) == 10 && load<u8>(IN + 7) == 27 && (cty() == 18764 || cty() == 17732 || cty() == 16707)) { shipping += 1499; } }
function r272(): void { if (qty >= 20 && idEnds(memory.data<u8>([0x41, 0x4d]), 2)) { discount += (subtotal - discount) * 1000 / 10000; } }
function r273(): void { if (coupon(memory.data<u8>([0x4d, 0x32, 0x37, 0x33, 0x46]), 5)) { fees += 495; } }
function r274(): void { if ((cty() == 21067 || cty() == 23118 || cty() == 16707) && load<u8>(IN + 6) == 10 && load<u8>(IN + 7) == 10) { fees += 495; } }
function r275(): void { if (load<u8>(IN + 6) == 2 && load<u8>(IN + 7) == 18 && (cty() == 21067 || cty() == 20302)) { shipping += 1499; } }
function r276(): void { if ((cty() == 21058 || cty() == 19534) && coupon(memory.data<u8>([0x56, 0x50, 0x46, 0x4c, 0x39, 0x59, 0x32]), 7)) { shipping += 199; } }
function r277(): void { if (coupon(memory.data<u8>([0x56, 0x44, 0x4b, 0x59, 0x4e]), 5)) { discount += 1000; } }
function r278(): void { if (coupon(memory.data<u8>([0x39, 0x50, 0x36, 0x33, 0x39, 0x4c]), 6)) { discount += (subtotal - discount) * 500 / 10000; } }
function r279(): void { if (skuStarts(memory.data<u8>([0x52, 0x58, 0x46, 0x2d]), 4)) { discount += (subtotal - discount) * 500 / 10000; } }
function r280(): void { if (wday == 2 && skuStarts(memory.data<u8>([0x57, 0x46, 0x57, 0x2d]), 4)) { shipping += 299; } }
function r281(): void { if (qty >= 20 && idEnds(memory.data<u8>([0x41, 0x57, 0x52]), 3)) { shipping += 299; } }
function r282(): void { if (coupon(memory.data<u8>([0x38, 0x34, 0x54, 0x35, 0x36, 0x58, 0x36, 0x52]), 8)) { discount += 2500; } }
function r283(): void { if (skuStarts(memory.data<u8>([0x53, 0x4e, 0x4c, 0x2d]), 4) && qty >= 10) { discount += (subtotal - discount) * 500 / 10000; } }
function r284(): void { if (skuStarts(memory.data<u8>([0x4d, 0x58, 0x46, 0x2d]), 4)) { shipping += 199; } }
function r285(): void { if ((cty() == 22605 || cty() == 21058) && load<u8>(IN + 6) == 2 && load<u8>(IN + 7) == 15) { discount += 2500; } }
function r286(): void { if (skuStarts(memory.data<u8>([0x43, 0x48, 0x54, 0x2d]), 4)) { taxBp += 250; } }
function r287(): void { if (load<u8>(IN + 6) == 9 && load<u8>(IN + 7) == 17) { taxBp += 50; } }
function r288(): void { if (coupon(memory.data<u8>([0x4d, 0x39, 0x51, 0x58, 0x33]), 5) && qty >= 10) { shipping += 199; } }
function r289(): void { if (load<u8>(IN + 6) == 1 && load<u8>(IN + 7) == 8 && qty >= 10) { taxBp += 250; } }
function r290(): void { if (skuStarts(memory.data<u8>([0x42, 0x50, 0x4c, 0x2d]), 4) && qty >= 10) { shipping += 199; } }
function r291(): void { if (idEnds(memory.data<u8>([0x56, 0x59, 0x41]), 3)) { discount += 2500; } }
function r292(): void { if (load<u8>(IN + 6) == 4 && load<u8>(IN + 7) == 27 && qty >= 20) { shipping += 199; } }
function r293(): void { if (idEnds(memory.data<u8>([0x58, 0x41, 0x4c]), 3) && (cty() == 19534 || cty() == 22605 || cty() == 17747)) { discount += (subtotal - discount) * 250 / 10000; } }
function r294(): void { if (idEnds(memory.data<u8>([0x57, 0x54]), 2)) { fees += 150; } }
function r295(): void { if (coupon(memory.data<u8>([0x57, 0x33, 0x47, 0x41, 0x56, 0x45]), 6)) { shipping += 199; } }
function r296(): void { if (coupon(memory.data<u8>([0x43, 0x32, 0x56, 0x56, 0x4d]), 5)) { discount += (subtotal - discount) * 1000 / 10000; } }
function r297(): void { if (skuStarts(memory.data<u8>([0x54, 0x41, 0x5a, 0x2d]), 4)) { discount += (subtotal - discount) * 1500 / 10000; } }
function r300(): void { if (load<u8>(IN + 3) == 2 && skuStarts(memory.data<u8>([0x56, 0x56, 0x53, 0x2d]), 4)) { fees += 1000; } }
function r301(): void { if (idEnds(memory.data<u8>([0x46, 0x4b]), 2) && qty >= 20) { fees += 1000; } }
function r302(): void { if ((cty() == 21067 || cty() == 16967) && load<u8>(IN + 6) == 8 && load<u8>(IN + 7) == 20) { shipping += 299; } }
function r303(): void { if (load<u8>(IN + 6) == 3 && load<u8>(IN + 7) == 22) { discount += (subtotal - discount) * 1000 / 10000; } }
function r304(): void { if (load<u8>(IN + 6) == 6 && load<u8>(IN + 7) == 18) { shipping += 199; } }
function r305(): void { if (coupon(memory.data<u8>([0x54, 0x4e, 0x4e, 0x59, 0x54, 0x56, 0x50, 0x44]), 8)) { discount += (subtotal - discount) * 1500 / 10000; } }
function r306(): void { if (qty >= 20 && load<u8>(IN + 6) == 10 && load<u8>(IN + 7) == 28) { shipping += 299; } }
function r308(): void { if (skuStarts(memory.data<u8>([0x44, 0x59, 0x5a, 0x2d]), 4) && subtotal >= 100000) { shipping += 199; } }
function r309(): void { if (load<u8>(IN + 6) == 2 && load<u8>(IN + 7) == 4) { shipping += 199; } }
function r310(): void { if (skuStarts(memory.data<u8>([0x47, 0x4c, 0x41, 0x2d]), 4)) { discount += 1000; } }
function r311(): void { if (coupon(memory.data<u8>([0x45, 0x50, 0x44, 0x39, 0x5a, 0x47, 0x48, 0x47]), 8)) { fees += 495; } }
function r312(): void { if (coupon(memory.data<u8>([0x56, 0x39, 0x34, 0x59, 0x39, 0x39, 0x44, 0x41]), 8) && load<u8>(IN + 2) == 1) { fees += 150; } }
function r313(): void { if (load<u8>(IN + 6) == 12 && load<u8>(IN + 7) == 6 && subtotal >= 250000) { taxBp += 550; } }

export function price(): void {
  subtotal = 0; qty = 0;
  const k = <i32>load<u8>(IN + 3);
  for (let i = 0; i < k; i++) {
    const at = IN + 80 + <usize>(i * 32);
    const q = <i64>load<u32>(at + 24);
    qty += q;
    subtotal += q * <i64>load<u32>(at + 28);
  }
  let y = <i32>load<u16>(IN + 4);
  const mo = <i32>load<u8>(IN + 6), d = <i32>load<u8>(IN + 7);
  if (mo < 3) y -= 1;
  wday = (y + y / 4 - y / 100 + y / 400 + WD[mo - 1] + d) % 7;
  discount = 0; fees = 0; taxBp = taxFor(cty());
  shipping = subtotal < 5000 ? 799 : 0;
  r000();
  r001();
  r002();
  r003();
  r004();
  r005();
  r006();
  r007();
  r008();
  r009();
  r010();
  r011();
  r013();
  r014();
  r017();
  r018();
  r019();
  r020();
  r021();
  r022();
  r023();
  r024();
  r025();
  r027();
  r028();
  r029();
  r030();
  r031();
  r032();
  r033();
  r034();
  r035();
  r036();
  r037();
  r038();
  r040();
  r041();
  r042();
  r043();
  r044();
  r045();
  r046();
  r047();
  r048();
  r049();
  r050();
  r051();
  r052();
  r053();
  r054();
  r055();
  r056();
  r057();
  r058();
  r059();
  r060();
  r061();
  r062();
  r063();
  r064();
  r065();
  r066();
  r067();
  r068();
  r069();
  r070();
  r071();
  r073();
  r074();
  r075();
  r077();
  r078();
  r079();
  r080();
  r081();
  r082();
  r083();
  r084();
  r085();
  r086();
  r087();
  r088();
  r089();
  r090();
  r091();
  r092();
  r093();
  r094();
  r095();
  r096();
  r097();
  r098();
  r099();
  r100();
  r101();
  r102();
  r103();
  r104();
  r105();
  r106();
  r107();
  r108();
  r109();
  r110();
  r111();
  r112();
  r113();
  r114();
  r115();
  r116();
  r117();
  r118();
  r119();
  r120();
  r121();
  r122();
  r123();
  r124();
  r125();
  r126();
  r127();
  r128();
  r129();
  r130();
  r131();
  r132();
  r133();
  r134();
  r135();
  r136();
  r137();
  r138();
  r139();
  r140();
  r141();
  r142();
  r143();
  r144();
  r145();
  r146();
  r147();
  r148();
  r149();
  r150();
  r152();
  r153();
  r154();
  r155();
  r156();
  r157();
  r158();
  r159();
  r160();
  r161();
  r162();
  r163();
  r164();
  r165();
  r166();
  r167();
  r168();
  r169();
  r170();
  r171();
  r172();
  r173();
  r174();
  r175();
  r176();
  r177();
  r178();
  r179();
  r180();
  r181();
  r182();
  r183();
  r184();
  r185();
  r186();
  r187();
  r188();
  r189();
  r190();
  r191();
  r192();
  r193();
  r194();
  r195();
  r196();
  r197();
  r198();
  r199();
  r200();
  r201();
  r202();
  r203();
  r204();
  r205();
  r206();
  r207();
  r208();
  r209();
  r210();
  r211();
  r212();
  r213();
  r214();
  r215();
  r216();
  r217();
  r218();
  r219();
  r220();
  r221();
  r222();
  r223();
  r224();
  r225();
  r226();
  r227();
  r228();
  r229();
  r230();
  r231();
  r232();
  r233();
  r234();
  r235();
  r236();
  r237();
  r238();
  r239();
  r241();
  r242();
  r243();
  r244();
  r245();
  r246();
  r247();
  r248();
  r249();
  r250();
  r251();
  r252();
  r253();
  r254();
  r255();
  r256();
  r257();
  r258();
  r260();
  r261();
  r263();
  r264();
  r265();
  r266();
  r267();
  r268();
  r269();
  r270();
  r271();
  r272();
  r273();
  r274();
  r275();
  r276();
  r277();
  r278();
  r279();
  r280();
  r281();
  r282();
  r283();
  r284();
  r285();
  r286();
  r287();
  r288();
  r289();
  r290();
  r291();
  r292();
  r293();
  r294();
  r295();
  r296();
  r297();
  r300();
  r301();
  r302();
  r303();
  r304();
  r305();
  r306();
  r308();
  r309();
  r310();
  r311();
  r312();
  r313();
  if (discount > subtotal) discount = subtotal;
  const taxable = subtotal - discount;
  const tax = taxable * taxBp / 10000;
  store<i64>(OUT, subtotal); store<i64>(OUT + 8, discount); store<i64>(OUT + 16, shipping);
  store<i64>(OUT + 24, fees); store<i64>(OUT + 32, tax); store<i64>(OUT + 40, taxable + shipping + fees + tax);
}
