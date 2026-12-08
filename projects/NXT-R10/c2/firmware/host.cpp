#include "display.hpp"

#include <charconv>
#include <iostream>
#include <string_view>

int main(int argc, char** argv) {
    if (argc != 4) {
        std::cerr << "usage: nxt-host NANO_UNITS UNIT_MASK (scalar|real|apparent|lat|lon)\n";
        return 2;
    }
    int64_t nano{};
    uint16_t units{};
    auto parse = [](std::string_view text, auto& value) {
        const auto result = std::from_chars(text.data(), text.data() + text.size(), value);
        return result.ec == std::errc{} && result.ptr == text.data()+text.size();
    };
    if (!parse(argv[1], nano) || !parse(argv[2], units)) return 2;
    const std::string_view kind = argv[3];
    using nxt::Measure;
    Measure measure;
    if (kind == "scalar") measure = Measure::scalar;
    else if (kind == "real") measure = Measure::real_power;
    else if (kind == "apparent") measure = Measure::apparent_power;
    else if (kind == "lat") measure = Measure::latitude;
    else if (kind == "lon") measure = Measure::longitude;
    else return 2;

    const bool scale = units == nxt::hertz || units == nxt::second || units == nxt::amp ||
                       units == nxt::volt || units == nxt::ohm || units == nxt::joule || units == nxt::power;
    const nxt::Mode mode{1, 1, units, measure, 1000, scale};
    const auto row = nxt::encode(mode, nano);
    const auto wire = nxt::serialize({row, {}, {}}, {true, true, true});
    std::cout << "state=" << static_cast<int>(row.state) << " digits=";
    for (auto digit : row.digits) std::cout << (digit < 0 ? '_' : static_cast<char>('0'+digit));
    std::cout << " decimal=" << static_cast<int>(row.dot)
              << " prefix=" << static_cast<int>(row.prefix) << " units=" << row.units
              << " cathodes=0x" << std::hex << wire.cathodes[0] << '\n';
    return row.state == nxt::State::valid ? 0 : 1;
}
