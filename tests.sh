#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
./axiomc --policy supervisor.policy xorshift.ax xorshift >/dev/null
for case in '0 123456789 123456789' '1 123456789 2714967881' '10000 123456789 3885381284' '15000000 123456789 568812248' '10000 0 0' '10000 4294967295 534861926'; do
  read -r n seed expected <<< "$case"
  actual="$(./xorshift "$n" "$seed")"
  [[ "$actual" == "$expected" ]] || { echo "FAIL $n $seed: $actual != $expected"; exit 1; }
  echo "PASS: n=$n seed=$seed => $actual"
done
cat > /tmp/axiom-selftest-$$.ax <<'SRC'
module nested;
let x: u32 = 0;
let i: u32 = 0;
while i < 3 {
  let j: u32 = 0;
  while j < 4 {
    x = x + 1;
    j = j + 1;
  }
  i = i + 1;
}
print x;
print 4294967295;
print 0;
SRC
TEMP="/tmp/axiom-selftest-$$"; trap 'rm -f "${TEMP}" "${TEMP}.ax" "${TEMP}.elf" "${TEMP}.err" "${TEMP}.policy"' EXIT
./axiomc --policy supervisor.policy "${TEMP}.ax" "${TEMP}.elf" >/dev/null
expected=$'12\n4294967295\n0'
actual="$("${TEMP}.elf")"
[[ "$actual" == "$expected" ]] || { echo "FAIL nested loops/numeric outputs: $actual"; exit 1; }
echo 'PASS: nested loops, max-u32 and zero printing'
if ./axiomc xorshift.ax "${TEMP}.elf" > /dev/null 2> "${TEMP}.err"; then echo 'FAIL: capability policy not enforced'; exit 1; fi
grep -q 'requires supervisor capability' "${TEMP}.err"
echo 'PASS: denied compilation when argv capability absent'
printf 'allow argv\n' > "${TEMP}.policy"
if ./axiomc --policy "${TEMP}.policy" xorshift.ax "${TEMP}.elf" > /dev/null 2> "${TEMP}.err"; then echo 'FAIL: stdout policy not enforced'; exit 1; fi
grep -q 'stdout' "${TEMP}.err"
echo 'PASS: denied compilation when stdout capability absent'
cat > "${TEMP}.ax" <<'SRC'
let x: u32 = 9999999999999;
SRC
if ./axiomc "${TEMP}.ax" "${TEMP}.elf" > /dev/null 2> "${TEMP}.err"; then echo 'FAIL: invalid u32 accepted'; exit 1; fi
grep -q 'must fit u32' "${TEMP}.err"
echo 'PASS: invalid u32 rejected'
echo 'All compiler tests passed.'

# v0.2 regression tests: overflow semantics, constant folding, reserved
# registers through Linux write syscalls, stack-spilled variables and
# code generation for normal (not fast-pathed) expressions.
TMPD="$(mktemp -d)"; trap 'rm -rf "$TMPD"' EXIT
cat > "$TMPD/regression.ax" <<'SRC'
let a: u32 = 4294967295;
a = a + 1;
print a;
let b: u32 = (2 + 3) << 4;
print b;
let c: u32 = 8;
let d: u32 = 2;
let e: u32 = 5;
let f: u32 = 6;
let g: u32 = 7;
let h: u32 = 8;
let j: u32 = 9;
print b ^ (c >> d);
print a + b + c + d + e + f + g + h + j;
let counter: u32 = 0;
let limit: u32 = 4;
while counter < limit {
  print counter;
  counter = counter + 1;
}
SRC
./axiomc --policy supervisor.policy "$TMPD/regression.ax" "$TMPD/regression" >/dev/null
actual="$("$TMPD/regression")"
expected=$'0\n80\n82\n125\n0\n1\n2\n3'
[[ "$actual" == "$expected" ]] || { echo "FAIL regression: $actual != $expected"; exit 1; }
echo "PASS: constant folding, u32 wrap, register/stack variables, printing within loops"
