#ifndef MOCK_ESP_TIMER_H
#define MOCK_ESP_TIMER_H
#include <stdint.h>
uint64_t esp_timer_get_time(void);
void esp_rom_delay_us(uint32_t us);
#endif
