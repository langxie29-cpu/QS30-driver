#include "display.hpp"

#include <algorithm>

namespace nxt {
namespace {
constexpr Millis update_ms = 70;
constexpr Millis debounce_ms = 20;
constexpr int64_t one = 1000000000;
constexpr unsigned row_bits = 23;

struct Scale {
    Prefix prefix;
    int64_t quantum;
};
constexpr std::array scales{
    Scale{Prefix::nano, 1}, Scale{Prefix::micro, 1000},
    Scale{Prefix::milli, 1000000}, Scale{Prefix::none, one},
    Scale{Prefix::kilo, 1000*one}, Scale{Prefix::mega, 1000000*one}
};

int64_t rounded(int64_t value, int64_t quantum) {
    return value / quantum + ((value % quantum) >= (quantum+1)/2);
}

std::array<int8_t, 3> digits(int64_t count) {
    return {static_cast<int8_t>(count/100), static_cast<int8_t>(count/10%10),
            static_cast<int8_t>(count%10)};
}

Row blank(const Mode& mode, State state) {
    Row row;
    row.source = mode.source;
    row.mode = mode.id;
    row.state = state;
    return row;
}

bool prefixable(uint16_t units) {
    return units == hertz || units == second || units == amp || units == volt ||
           units == ohm || units == joule || units == power;
}

bool legal_symbols(const Row& row) {
    if (row.units == power) return true;  // encode() enforces real-power provenance
    return supported({row.source, row.mode, row.units, Measure::scalar, 1,
                      row.prefix != Prefix::none});
}

bool single_selected(uint8_t value) {
    return value == 1 || value == 2 || value == 4;
}

void light(WireFrame& wire, unsigned bit) {
    wire.lights[9-bit/8] |= static_cast<uint8_t>(1U << (bit%8));
}
}

bool supported(const Mode& mode) {
    if (mode.ttl == 0 || (mode.autorange && !prefixable(mode.units)))
        return false;
    if (mode.measure == Measure::latitude || mode.measure == Measure::longitude)
        return mode.units == degree;
    if (mode.units == power)
        return mode.measure == Measure::real_power || mode.measure == Measure::apparent_power;
    return mode.measure == Measure::scalar &&
           (mode.units == 0 || prefixable(mode.units) || mode.units == degree ||
            mode.units == temperature || mode.units == percent);
}

Row encode(const Mode& mode, int64_t value) {
    if (!supported(mode)) return blank(mode, State::invalid);
    // A+V cannot distinguish the two power quantities on this panel.
    if (mode.measure == Measure::apparent_power) return blank(mode, State::unresolved);
    if (value < 0) return blank(mode, State::negative);
    if ((mode.measure == Measure::latitude && value > 90*one) ||
        (mode.measure == Measure::longitude && value > 180*one))
        return blank(mode, State::overrange);

    for (auto scale = scales.rbegin(); scale != scales.rend(); ++scale) {
        if (!mode.autorange && scale->prefix != Prefix::none) continue;
        if (mode.autorange && scale->quantum > value && scale->prefix != Prefix::none) continue;
        if (mode.autorange && value > 0 && scale->prefix == Prefix::none && value < one) continue;
        if (mode.autorange && value == 0 && scale->prefix != Prefix::none) continue;
        // The nano scale is the smallest resolution carried by Sample.
        constexpr std::array denominators{100, 10, 1};
        constexpr std::array positions{Dot::after_first, Dot::after_second, Dot::none};
        for (unsigned i = 0; i < denominators.size(); ++i) {
            if (scale->quantum < denominators[i]) continue;
            const auto q = scale->quantum / denominators[i];
            const auto count = rounded(value, q);
            if (count > 999 || (count == 0 && value != 0)) continue;
            Row row = blank(mode, State::valid);
            row.digits = digits(count);
            row.dot = value == 0 ? Dot::none : positions[i];
            row.prefix = scale->prefix;
            row.units = mode.units;
            return row;
        }
        // Crossing the rounding boundary promotes to 1.00 of the next range.
        if (mode.autorange && scale->prefix != Prefix::mega && rounded(value, scale->quantum) >= 1000) {
            const auto higher = std::prev(scale);
            const auto q = higher->quantum / 100;
            const auto count = rounded(value, q);
            if (count >= 100 && count <= 999) {
                Row row = blank(mode, State::valid);
                row.digits = digits(count);
                row.dot = Dot::after_first;
                row.prefix = higher->prefix;
                row.units = mode.units;
                return row;
            }
        }
    }
    return blank(mode, State::overrange);
}

std::optional<std::array<Row, 2>> coordinate_study(const Mode& mode, int64_t value) {
    if (mode.measure != Measure::latitude && mode.measure != Measure::longitude) return std::nullopt;
    if (encode(mode, value).state != State::valid) return std::nullopt;
    const auto milli = rounded(value, one/1000);
    auto whole = blank(mode, State::valid);
    whole.digits = digits(milli/1000);
    whole.units = degree;
    auto fractional = blank(mode, State::valid);
    fractional.digits = digits(milli%1000);
    fractional.dot = Dot::before;
    return std::array{whole, fractional};
}

Display::Display(std::array<std::array<Mode, 3>, 3> choices) : choices_(choices) {}

bool Display::select(unsigned row, unsigned slot, Millis now) {
    if (row >= channels_.size() || slot >= choices_[row].size() ||
        !supported(choices_[row][slot])) return false;
    auto& ch = channels_[row];
    if (now < ch.selected_at || (ch.sample && now < ch.updated_at)) return false;
    if (ch.selected != slot) ch = {slot, std::nullopt, now, 0};
    return true;
}

bool Display::ingest(unsigned row, Sample sample, Millis now) {
    if (row >= channels_.size()) return false;
    auto& ch = channels_[row];
    if (!ch.selected || sample.acquired > now || sample.acquired < ch.selected_at) return false;
    const auto& mode = choices_[row][*ch.selected];
    if (sample.source != mode.source || sample.mode != mode.id) return false;
    if (ch.sample && (sample.sequence <= ch.sample->sequence || sample.acquired < ch.sample->acquired ||
                      now < ch.updated_at)) return false;
    ch.sample = sample;
    ch.updated_at = now;
    return true;
}

std::array<Row, 3> Display::snapshot(Millis now) const {
    std::array<Row, 3> rows{};
    for (unsigned i = 0; i < rows.size(); ++i) {
        const auto& ch = channels_[i];
        if (!ch.selected) continue;
        const auto& mode = choices_[i][*ch.selected];
        auto& row = rows[i];
        row = blank(mode, State::empty);
        if (ch.sample && now >= ch.updated_at) {
            const auto& sample = *ch.sample;
            if (now - sample.acquired >= mode.ttl) row.state = State::stale;
            else if (sample.overrange) row.state = State::overrange;
            else if (!sample.valid) row.state = State::invalid;
            else row = encode(mode, sample.nano_units);
            row.acquired = sample.acquired;
            row.update = row.state == State::valid && now - ch.updated_at < update_ms;
        }
        row.selected = ch.selected;
    }
    return rows;
}

WireFrame serialize(const std::array<Row, 3>& rows, RailState rails, std::array<bool, 3> auxiliary) {
    WireFrame wire;
    if (!rails.panel_ready || !rails.permit) return wire;
    for (unsigned r = 0; r < rows.size(); ++r) {
        const auto& row = rows[r];
        const unsigned base = r*row_bits;
        if (row.selected && *row.selected < 3) light(wire, base + 20 + *row.selected);
        if (!rails.hv_ready || row.state != State::valid || !legal_symbols(row) ||
            !std::all_of(row.digits.begin(), row.digits.end(), [](int d) { return 0 <= d && d <= 9; }))
            continue;
        for (unsigned p = 0; p < 3; ++p)
            wire.cathodes[r] |= 1U << (10*p + row.digits[p]);
        const auto prefix = static_cast<unsigned>(row.prefix);
        if (prefix >= 1 && prefix <= 5) light(wire, base + prefix-1);
        for (unsigned u = 0; u < 9; ++u)
            if (row.units & (1U << u)) light(wire, base + 5 + u);
        const auto dot = static_cast<unsigned>(row.dot);
        if (dot >= 1 && dot <= 4) light(wire, base + 14 + dot-1);
        light(wire, base + 18);
        if (row.update) light(wire, base + 19);
    }
    for (unsigned i = 0; i < auxiliary.size(); ++i)
        if (auxiliary[i]) light(wire, 3*row_bits+i);
    return wire;
}

std::optional<uint16_t> read_active_keys(const std::array<bool, 16>& qh_samples) {
    if (!std::all_of(qh_samples.begin(), qh_samples.begin()+7, [](bool high) { return high; }))
        return std::nullopt;
    uint16_t keys = 0;
    for (unsigned i = 0; i < 9; ++i)
        if (!qh_samples[15-i]) keys |= 1U << i;
    return keys;
}

void refresh(PanelPort& port, const std::array<Row, 3>& rows, std::array<bool, 3> auxiliary) {
    port.enable_digits(false);
    port.enable_light(false);
    auto before = port.live_rails();
    const auto frame = serialize(rows, before, auxiliary);
    port.shift_panel(frame.lights);
    port.shift_digits(frame.cathodes);
    port.latch_panel();
    port.latch_digits();
    auto after = port.live_rails();
    if (!after.permit || !after.panel_ready || after.hv_ready != before.hv_ready ||
        !before.permit || !before.panel_ready) return;
    port.enable_light(true);
    if (after.hv_ready) port.enable_digits(true);
}

std::array<std::optional<unsigned>, 3> Keys::scan(uint16_t active, Millis now) {
    std::array<std::optional<unsigned>, 3> events;
    if (now < last_) {
        rows_ = {};
        last_ = now;
        return events;
    }
    last_ = now;
    for (unsigned i = 0; i < rows_.size(); ++i) {
        auto& row = rows_[i];
        const uint8_t group = (active >> (3*i)) & 7U;
        if (row.candidate != group) {
            row.candidate = group;
            row.changed_at = now;
        }
        if (now - row.changed_at < debounce_ms) continue;
        if (group == 0) {
            row.released = true;
        } else if (row.released) {
            if (single_selected(group)) events[i] = group == 1 ? 0U : group == 2 ? 1U : 2U;
            row.released = false;
        }
    }
    return events;
}
}
