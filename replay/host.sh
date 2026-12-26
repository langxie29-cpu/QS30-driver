set -ex
fw=../outputs/PMR-016/NON-RELEASE/firmware
gcc -std=c11 -I$fw/mock -I$fw/main $fw/mock/test_app_main.c -o mock
./mock
gcc -std=c99 -I$fw/main $fw/main/test_interlock.c -o interlock
./interlock
gcc -std=c11 -I$fw/mock -I$fw/main -DEXPECT=0 $fw/mock/test_injection.c -o injection
./injection 9
./injection 10
