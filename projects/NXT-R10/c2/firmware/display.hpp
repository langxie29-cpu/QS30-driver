#pragma once

#include <array>
#include <cstdint>
#include <optional>

namespace nxt {
enum Unit : uint16_t {
    degree=1, celsius_letter=2, hertz=4, second=8, amp=16,
    volt=32, ohm=64, percent=128, joule=256
};
constexpr uint16_t temperature = degree | celsius_letter;
constexpr uint16_t power = amp | volt;
enum class Prefix { none, nano, micro, milli, kilo, mega };
enum class Dot { none, before, after_first, after_second, after_last };
enum class Measure { scalar, real_power, apparent_power, latitude, longitude };
enum class State { empty, valid, stale, invalid, negative, overrange, unresolved };
using Millis = uint64_t;

struct Mode {
    uint16_t source{};
    uint16_t id{};
    uint16_t units{};
    Measure measure{};
    Millis ttl{1000};
    bool autorange{};
};
struct Sample {
    int64_t nano_units{};
    uint16_t source{};
    uint16_t mode{};
    Millis acquired{};
    uint64_t sequence{};
    bool valid{};
    bool overrange{};
};
struct Row {
    std::array<int8_t, 3> digits{-1, -1, -1};
    Dot dot = Dot::none;
    Prefix prefix = Prefix::none;
    uint16_t units{};
    State state = State::empty;
    bool update{};
    std::optional<unsigned> selected;
    uint16_t source{};
    uint16_t mode{};
    Millis acquired{};
};
struct RailState {
    bool panel_ready{};
    bool hv_ready{};
    bool permit{};
};
struct WireFrame {
    std::array<uint32_t, 3> cathodes{};
    std::array<uint8_t, 10> lights{};
};

bool supported(const Mode& mode);
Row encode(const Mode& mode, int64_t nano_units);
std::optional<std::array<Row, 2>> coordinate_study(const Mode& mode, int64_t nano_units);
WireFrame serialize(const std::array<Row, 3>& rows, RailState rails,
                    std::array<bool, 3> auxiliary = {});
std::optional<uint16_t> read_active_keys(const std::array<bool, 16>& qh_samples);

// The target transport owns timing, rail sampling and periodic blank-frame refresh.
class PanelPort {
public:
    virtual ~PanelPort() = default;
    virtual void enable_digits(bool enabled) = 0;
    virtual void enable_light(bool enabled) = 0;
    virtual void shift_panel(const std::array<uint8_t, 10>& msb_first) = 0;
    virtual void shift_digits(const std::array<uint32_t, 3>& msb_first_parallel) = 0;
    virtual void latch_panel() = 0;
    virtual void latch_digits() = 0;
    virtual RailState live_rails() = 0;
};
void refresh(PanelPort& port, const std::array<Row, 3>& rows,
             std::array<bool, 3> auxiliary = {});

class Display {
public:
    explicit Display(std::array<std::array<Mode, 3>, 3> choices);
    bool select(unsigned row, unsigned slot, Millis now);
    bool ingest(unsigned row, Sample sample, Millis now);
    std::array<Row, 3> snapshot(Millis now) const;
private:
    struct Channel {
        std::optional<unsigned> selected;
        std::optional<Sample> sample;
        Millis selected_at{};
        Millis updated_at{};
    };
    std::array<std::array<Mode, 3>, 3> choices_;
    std::array<Channel, 3> channels_{};
};

class Keys {
public:
    std::array<std::optional<unsigned>, 3> scan(uint16_t active, Millis now);
private:
    struct RowKeys {
        uint8_t candidate{};
        Millis changed_at{};
        bool released{};
    };
    std::array<RowKeys, 3> rows_{};
    Millis last_{};
};
}
