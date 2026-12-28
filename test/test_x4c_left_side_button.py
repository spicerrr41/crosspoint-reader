"""Compile the X4 Classic left-side Left stand-in; run with python3 test/test_x4c_left_side_button.py."""

from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / "src/MappedInputManager.cpp").read_text()
mapping = source[source.index("bool MappedInputManager::isNavDirectionSwapped()"):
                 source.index("namespace {", source.index("bool MappedInputManager::mapButton("))]
reader = (ROOT / "src/activities/reader/ReaderUtils.h").read_text()
detect_turn = reader[reader.index("struct FrontPageTurnButtons"):reader.index("struct TouchPageTurn")]

stub = r"""
#pragma once
#include <cstdint>
struct HalGPIO {
  enum { BTN_BACK, BTN_CONFIRM, BTN_LEFT, BTN_RIGHT, BTN_UP, BTN_DOWN, BTN_POWER };
  int pressed = -1;
  bool hasTouch() const { return false; }
  bool wasPressed(uint8_t b) const { return pressed == b; }
  bool wasReleased(uint8_t b) const { return pressed == b; }
  bool isPressed(uint8_t b) const { return pressed == b; }
  bool isPowerButtonPhysicallyPressed() const { return isPressed(BTN_POWER); }
};
"""
harness = r"""
#include <cassert>
#include <cstdint>
#define FREEINK_DEVICE_X4CLASSIC 1
#define private public
#include "MappedInputManager.h"
#undef private
class GfxRenderer {
 public:
  enum Orientation { Portrait, LandscapeClockwise, PortraitInverted, LandscapeCounterClockwise };
  Orientation orientation = Portrait;
  Orientation getOrientation() const { return orientation; }
};
struct CrossPointSettings {
  enum { PREV_NEXT, NEXT_PREV, SIDE_BUTTONS_DISABLED, NEXT_NEXT, PREV_PREV };
  enum { OFF };
  enum SHORT_PWRBTN { PAGE_TURN };
  uint8_t longPressButtonBehavior = OFF, shortPwrBtn = 255;
  bool tiltPageTurn = false;
  uint8_t frontButtonBack = 0, frontButtonConfirm = 1, frontButtonLeft = 2, frontButtonRight = 3;
  uint8_t frontButtonFollowOrientation = 0, sideButtonFollowOrientation = 0, sideButtonLayout = PREV_NEXT;
} SETTINGS;
""" + mapping + r"""
bool MappedInputManager::wasPressed(Button b) const { return mapButton(b, &HalGPIO::wasPressed); }
bool MappedInputManager::wasReleased(Button b) const { return mapButton(b, &HalGPIO::wasReleased); }
bool MappedInputManager::wasLongPressed(Button, unsigned long) const { return false; }
bool MappedInputManager::mapFrontKey(Button b, bool (HalGPIO::*fn)(uint8_t) const) const {
  if (b == Button::Left) return (gpio.*fn)(SETTINGS.frontButtonLeft);
  if (b == Button::Right) return (gpio.*fn)(SETTINGS.frontButtonRight);
  return mapButton(b, fn);
}
bool MappedInputManager::wasFrontKeyPressed(Button b) const { return mapFrontKey(b, &HalGPIO::wasPressed); }
bool MappedInputManager::wasFrontKeyReleased(Button b) const { return mapFrontKey(b, &HalGPIO::wasReleased); }
bool MappedInputManager::wasFrontKeyLongPressed(Button, unsigned long) const { return false; }
struct {
  bool wasTiltedForward() const { return false; }
  bool wasTiltedBack() const { return false; }
} halTiltSensor;
constexpr unsigned long SKIP_HOLD_MS = 700;
""" + detect_turn + r"""
int main() {
  HalGPIO gpio;
  GfxRenderer renderer;
  MappedInputManager input(gpio, renderer);
  using Button = MappedInputManager::Button;
  using Query = bool (HalGPIO::*)(uint8_t) const;
  const Query queries[] = {&HalGPIO::wasPressed, &HalGPIO::wasReleased, &HalGPIO::isPressed};

  auto check = [&](int physical) {
    gpio.pressed = physical;
    for (Query query : queries) {
      const bool leftSide = physical == HalGPIO::BTN_UP;
      const bool frontLeft = physical == SETTINGS.frontButtonLeft;
      assert(input.mapButton(Button::Left, query) == (frontLeft || leftSide));
      assert(input.mapButton(Button::Up, query) == false);
      assert(input.mapButton(Button::Down, query) == (physical == HalGPIO::BTN_DOWN));
      assert(input.mapButton(Button::Back, query) == (physical == SETTINGS.frontButtonBack));
      assert(input.mapButton(Button::Confirm, query) == (physical == SETTINGS.frontButtonConfirm));
      assert(input.mapButton(Button::Right, query) == (physical == SETTINGS.frontButtonRight));
      assert(input.mapButton(Button::Power, query) == (physical == HalGPIO::BTN_POWER));
      const bool pageBack = SETTINGS.sideButtonLayout == CrossPointSettings::PREV_NEXT
                                ? leftSide
                                : physical == HalGPIO::BTN_DOWN;
      const bool pageForward = SETTINGS.sideButtonLayout == CrossPointSettings::PREV_NEXT
                                   ? physical == HalGPIO::BTN_DOWN
                                   : leftSide;
      if (SETTINGS.sideButtonLayout == CrossPointSettings::PREV_NEXT ||
          SETTINGS.sideButtonLayout == CrossPointSettings::NEXT_PREV) {
        assert(input.mapButton(Button::PageBack, query) == pageBack);
        assert(input.mapButton(Button::PageForward, query) == pageForward);
      }
      const bool navPrevious = input.mapButton(Button::Up, query) || input.mapButton(Button::Left, query);
      assert(input.mapButton(Button::NavPrevious, query) == navPrevious);
    }
  };

  for (uint8_t layout : {CrossPointSettings::PREV_NEXT, CrossPointSettings::NEXT_PREV}) {
    SETTINGS.sideButtonLayout = layout;
    for (int physical = 0; physical < 7; ++physical) check(physical);
  }

  // Front remap must not take Left away from the left side key.
  SETTINGS.frontButtonLeft = HalGPIO::BTN_RIGHT;
  SETTINGS.frontButtonRight = HalGPIO::BTN_LEFT;
  SETTINGS.sideButtonLayout = CrossPointSettings::PREV_NEXT;
  gpio.pressed = HalGPIO::BTN_UP;
  assert(input.mapButton(Button::Left, &HalGPIO::wasPressed));
  assert(!input.mapButton(Button::Up, &HalGPIO::wasPressed));
  gpio.pressed = HalGPIO::BTN_RIGHT;
  assert(input.mapButton(Button::Left, &HalGPIO::wasPressed));
  gpio.pressed = HalGPIO::BTN_LEFT;
  assert(input.mapButton(Button::Right, &HalGPIO::wasPressed));
  assert(!input.mapButton(Button::Left, &HalGPIO::wasPressed));

  // Reader paging keeps default side-key directions, including inverted and NEXT_PREV.
  SETTINGS.frontButtonLeft = HalGPIO::BTN_LEFT;
  SETTINGS.frontButtonRight = HalGPIO::BTN_RIGHT;
  SETTINGS.sideButtonLayout = CrossPointSettings::PREV_NEXT;
  renderer.orientation = GfxRenderer::Portrait;
  gpio.pressed = HalGPIO::BTN_UP;
  auto turn = detectPageTurn(input);
  assert(turn.prev && !turn.next);
  renderer.orientation = GfxRenderer::PortraitInverted;
  turn = detectPageTurn(input);
  assert(!turn.prev && turn.next);
  renderer.orientation = GfxRenderer::Portrait;
  SETTINGS.sideButtonLayout = CrossPointSettings::NEXT_PREV;
  turn = detectPageTurn(input);
  assert(!turn.prev && turn.next);
  gpio.pressed = HalGPIO::BTN_DOWN;
  turn = detectPageTurn(input);
  assert(turn.prev && !turn.next);
  gpio.pressed = HalGPIO::BTN_RIGHT;
  turn = detectPageTurn(input);
  assert(!turn.prev && turn.next);
}
"""

with tempfile.TemporaryDirectory() as directory:
    tmp = Path(directory)
    (tmp / "HalGPIO.h").write_text(stub)
    (tmp / "x4c_left.cpp").write_text(harness)
    subprocess.run(
        ["c++", "-std=c++20", "-Wall", "-Wextra", "-Werror", "-I" + directory, "-I" + str(ROOT / "src"),
         str(tmp / "x4c_left.cpp"), "-o", str(tmp / "x4c_left")],
        check=True,
    )
    subprocess.run([str(tmp / "x4c_left")], check=True)
print("Passed: X4 Classic left side key reports Left, keeps side-key page turns, and ignores front remap")
