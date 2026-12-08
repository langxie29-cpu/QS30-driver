#include "display.hpp"

#include <algorithm>
#include <cassert>
#include <iostream>
#include <limits>
#include <string>

using namespace nxt;
constexpr int64_t one = 1000000000;
constexpr Mode volts{1, 10, volt, Measure::scalar, 100, true};
constexpr Mode cpu{2, 20, temperature, Measure::scalar, 100, false};
constexpr Mode real{3, 30, power, Measure::real_power, 100, true};
constexpr Mode apparent{3, 31, power, Measure::apparent_power, 100, true};
constexpr Mode lng{4, 40, degree, Measure::longitude, 100, false};
constexpr Mode lat{4, 41, degree, Measure::latitude, 100, false};

bool lit(const WireFrame& wire, unsigned bit) {
    return wire.lights[9-bit/8] & (1U << (bit%8));
}

void test_numeric() {
    assert(!supported({0, 0, celsius_letter, Measure::scalar, 100, false}));
    assert(!supported({0, 0, hertz|second, Measure::scalar, 100, false}));
    assert(!supported({0, 0, power, Measure::scalar, 100, true}));
    assert(encode(apparent, 3*one).state == State::unresolved);
    assert(encode(real, 3*one).units == (amp|volt));
    assert(encode(cpu, -one).state == State::negative);
    assert(encode(cpu, std::numeric_limits<int64_t>::min()).state == State::negative);
    assert(encode(volts, std::numeric_limits<int64_t>::max()).state == State::overrange);
    assert(encode(cpu, 0).dot == Dot::none);
    assert(encode(cpu, one/1000).state == State::overrange);
    assert(encode(volts, 1).prefix == Prefix::nano);
    assert(encode(volts, 1000).prefix == Prefix::micro);
    assert(encode(volts, 999600).prefix == Prefix::milli);
    assert(encode(volts, 999*one + 600000000).prefix == Prefix::kilo);
    assert(encode(volts, 999500*one).prefix == Prefix::mega);
    assert(encode(volts, 0).prefix == Prefix::none);
    assert(encode(lat, 91*one).state == State::overrange);
    assert(encode(lng, 180*one).state == State::valid);
    assert(encode(lng, 181*one).state == State::overrange);
    assert(!coordinate_study(lng, -120*one));
    auto split = coordinate_study(lng, 119999600000);
    assert(split && (*split)[0].digits == (std::array<int8_t, 3>{1,2,0}));
    assert((*split)[1].digits == (std::array<int8_t, 3>{0,0,0}));
    assert((*split)[1].dot == Dot::before);
    assert(encode(lat, 31512456789).digits == (std::array<int8_t, 3>{3,1,5}));

    unsigned cases = 0;
    for (const int64_t scale : {1LL, 1000LL, 1000000LL, 1000000000LL,
                                1000000000000LL, 1000000000000000LL}) {
        for (int64_t n = 1; n <= 999; ++n) {
            const auto row = encode(volts, n*scale);
            assert(row.state == State::valid && row.units == volt);
            assert(std::all_of(row.digits.begin(), row.digits.end(), [](int d) { return d >= 0 && d <= 9; }));
            ++cases;
        }
    }
    std::cout << cases << " auto-range inputs passed\n";
}

void test_channels() {
    Display d({{{volts,cpu,real},{cpu,volts,real},{real,volts,cpu}}});
    assert(!d.select(3,0,0) && !d.select(0,3,0));
    assert(d.select(0,0,10) && d.select(1,0,10) && d.select(2,0,10));
    assert(d.ingest(0, {5*one,1,10,10,1,true,false}, 10));
    assert(d.ingest(1, {42*one,2,20,11,1,true,false}, 11));
    assert(d.ingest(2, {6*one,3,30,10,1,true,true}, 11));
    assert(!d.ingest(0, {5*one,1,10,10,1,true,false}, 12));
    assert(!d.ingest(0, {5*one,1,10,20,2,true,false}, 12));
    assert(!d.ingest(0, {5*one,2,10,11,2,true,false}, 12));
    assert(d.snapshot(11)[0].acquired == 10 && d.snapshot(11)[0].source == 1);
    assert(d.snapshot(11)[0].update);
    assert(d.snapshot(11)[2].state == State::overrange && !d.snapshot(11)[2].update);
    assert(!d.snapshot(80)[0].update && d.snapshot(80)[1].update);
    assert(d.ingest(0, {5*one,1,10,81,2,true,false}, 81));
    assert(d.snapshot(81)[0].update);
    assert(d.snapshot(181)[0].state == State::stale);
    assert(d.select(0,1,200));
    assert(!d.ingest(0, {3*one,2,20,199,3,true,false}, 201));
    assert(d.snapshot(201)[0].state == State::empty && d.snapshot(201)[0].selected == 1);
    assert(d.ingest(0, {3*one,2,20,200,1,false,false}, 201));
    assert(d.snapshot(201)[0].state == State::invalid);
}

void test_panel() {
    auto row = encode(cpu, 23600000000);
    row.update = true;
    row.selected = 2;
    assert(row.digits == (std::array<int8_t,3>{2,3,6}));
    for (unsigned pos = 0; pos <= 4; ++pos) {
        row.dot = static_cast<Dot>(pos);
        auto wire = serialize({row,row,row}, {true,true,true}, {true,true,true});
        assert(wire.cathodes[2] == ((1U<<2) | (1U<<13) | (1U<<26)));
        for (unsigned r = 0; r < 3; ++r) {
            unsigned base = r*23;
            for (unsigned i = 0; i < 5; ++i) assert(!lit(wire, base+i));
            for (unsigned i = 0; i < 9; ++i) assert(lit(wire, base+5+i) == (i < 2));
            for (unsigned i = 1; i <= 4; ++i) assert(lit(wire, base+13+i) == (i == pos));
            assert(lit(wire, base+18) && lit(wire, base+19) && lit(wire, base+22));
        }
        for (unsigned bit = 69; bit <= 71; ++bit) assert(lit(wire, bit));
        for (unsigned bit = 72; bit < 80; ++bit) assert(!lit(wire, bit));
    }
    auto low = serialize({row,{},{}}, {true,false,true});
    assert(low.cathodes[0] == 0 && lit(low,22) && !lit(low,18));
    auto off = serialize({row,{},{}}, {false,true,true});
    assert(off.cathodes[0] == 0 && !lit(off,22));
    auto invalid = row;
    invalid.units = second | degree;
    auto unsafe = serialize({invalid,{},{}}, {true,true,true});
    assert(!lit(unsafe,18) && unsafe.cathodes[0] == 0);
}

void test_controls() {
    Keys keys;
    assert(!keys.scan(1, 0)[0] && !keys.scan(1, 30)[0]); // held at boot
    keys.scan(0, 31);
    keys.scan(0, 51);
    assert(!keys.scan(1,52)[0]);
    assert(!keys.scan(0,53)[0]);
    assert(!keys.scan(1|8,54)[0]);
    auto events = keys.scan(1|8,74);
    assert(events[0] == 0 && events[1] == 0 && !events[2]);
    assert(!keys.scan(1,100)[0]);
    keys.scan(0,101);
    keys.scan(0,121);
    keys.scan(3,122);
    assert(!keys.scan(3,142)[0]);
    keys.scan(2,143);
    assert(!keys.scan(2,163)[0]);
    assert(!keys.scan(0,1)[0]); // clock rollback drops debouncer state
    std::array<bool, 16> qh{};
    qh.fill(true);
    for (unsigned i = 0; i < 9; ++i) {
        qh[15-i] = false;
        assert(read_active_keys(qh) == (1U << i));
        qh[15-i] = true;
    }
    qh[0] = false;
    assert(!read_active_keys(qh));
}

struct RecordedPort : PanelPort {
    std::string operation;
    std::array<RailState,2> rails{{{true,true,true}, {true,true,true}}};
    unsigned reads = 0;
    void enable_digits(bool e) override { operation += e ? "D" : "d"; }
    void enable_light(bool e) override { operation += e ? "L" : "l"; }
    void shift_panel(const std::array<uint8_t, 10>&) override { operation += "p"; }
    void shift_digits(const std::array<uint32_t, 3>&) override { operation += "s"; }
    void latch_panel() override { operation += "b"; }
    void latch_digits() override { operation += "h"; }
    RailState live_rails() override { operation += "r"; return rails[reads++]; }
};

void test_refresh() {
    auto r = encode(volts, one);
    RecordedPort ok;
    refresh(ok, {r,{},{}});
    assert(ok.operation == "dlrpsbhrLD");
    RecordedPort lost_hv;
    lost_hv.rails[1].hv_ready = false;
    refresh(lost_hv, {r,{},{}});
    assert(lost_hv.operation == "dlrpsbhr");
    RecordedPort low_voltage;
    low_voltage.rails[0].hv_ready = low_voltage.rails[1].hv_ready = false;
    refresh(low_voltage, {r,{},{}});
    assert(low_voltage.operation == "dlrpsbhrL");
}

int main() {
    test_numeric();
    test_channels();
    test_panel();
    test_controls();
    test_refresh();
    std::cout << "numeric / channel validity / wire mapping / keys / blanking passed\n";
}
