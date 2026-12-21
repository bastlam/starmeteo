#include <unity.h>
#include "input_validation.h"

void test_numbers() {
  int integer = 9;
  float real = 9;
  TEST_ASSERT_TRUE(parseInteger(" 127 ", 1, 127, integer));
  TEST_ASSERT_EQUAL_INT(127, integer);
  TEST_ASSERT_FALSE(parseInteger("1abc", 1, 127, integer));
  TEST_ASSERT_FALSE(parseInteger("", 1, 127, integer));
  TEST_ASSERT_FALSE(parseInteger("128", 1, 127, integer));
  TEST_ASSERT_TRUE(parseReal("-4.5", -90, 90, real));
  TEST_ASSERT_FALSE(parseReal("nan", -90, 90, real));
  TEST_ASSERT_FALSE(parseReal("12x", -90, 90, real));
  TEST_ASSERT_FALSE(parseReal("", -90, 90, real));
}

void test_schedule() {
  uint64_t mask = 0;
  TEST_ASSERT_TRUE(parseSchedule("0, 3-5", 59, mask));
  TEST_ASSERT_EQUAL_UINT64((1ULL << 0) | (1ULL << 3) | (1ULL << 4) |
                           (1ULL << 5), mask);
  TEST_ASSERT_TRUE(parseSchedule("*", 23, mask));
  TEST_ASSERT_EQUAL_UINT64(0xffffffULL, mask);
  const char *invalid[] = {"", "x", "1x", "1-", "-1", "3-1", "60", "1,,2",
                           "1,", "1-2-3", "999999999999999999999999"};
  for (const char *value : invalid) {
    mask = 42;
    TEST_ASSERT_FALSE(parseSchedule(value, 59, mask));
    TEST_ASSERT_EQUAL_UINT64(42, mask);
  }
}

void test_radio_limits() {
  TEST_ASSERT_TRUE(validRadioSettings(466.20625f, 2));
  TEST_ASSERT_FALSE(validRadioSettings(466.20625f, -3));
  TEST_ASSERT_FALSE(validRadioSettings(466.20625f, 18));
  TEST_ASSERT_TRUE(validRadioSettings(466.20625f, 20));
  TEST_ASSERT_FALSE(validRadioSettings(136, 2));
  TEST_ASSERT_FALSE(validRadioSettings(526, 2));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_numbers);
  RUN_TEST(test_schedule);
  RUN_TEST(test_radio_limits);
  return UNITY_END();
}
