B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"
for u in "$@"; do bash runfleet.sh $u; ("$B" -b rig-$u.blend -P chk1.py -- $u 2>&1 | grep -E "^CK|Error|line [0-9]" | grep -vi hip.dyn) & ("$B" -b rig-$u.blend -P view1.py -- $u 2>&1 | grep -E "Error|line [0-9]" | grep -vi hip.dyn) & wait; date +%T; done
