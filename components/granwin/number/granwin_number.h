#pragma once

#include <cmath>

#include "esphome/components/granwin/granwin.h"
#include "esphome/components/number/number.h"

namespace esphome::granwin {

/// The state follows the MCU's report, not the command.
class GranwinNumber final : public number::Number {
 public:
  void set_granwin_parent(Granwin *parent) { this->parent_ = parent; }
  void set_datapoint_id(uint8_t datapoint_id) { this->datapoint_id_ = datapoint_id; }
  void set_signed(bool is_signed) { this->signed_ = is_signed; }
  void register_listeners() {
    this->parent_->register_listener(this->datapoint_id_, [this](const GranwinDatapoint &datapoint) {
      if (this->signed_) {
        this->publish_state(datapoint.value_signed());
      } else {
        this->publish_state(datapoint.value);
      }
    });
  }

 protected:
  void control(float value) override {
    // a negative value goes out as two's complement in the datapoint's size
    auto raw = static_cast<int32_t>(std::lround(value));
    this->parent_->set_datapoint_value(this->datapoint_id_, static_cast<uint32_t>(raw));
  }

  Granwin *parent_{nullptr};
  uint8_t datapoint_id_{0};
  bool signed_{false};
};

}  // namespace esphome::granwin
