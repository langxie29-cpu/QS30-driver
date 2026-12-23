set -eu
cd firmware
gcc -std=c11 -Imock -Imain mock/test_app_main.c -o /tmp/mock
/tmp/mock >host-tests.txt
gcc -std=c99 -Imain main/test_interlock.c -o /tmp/interlock
/tmp/interlock >>host-tests.txt
