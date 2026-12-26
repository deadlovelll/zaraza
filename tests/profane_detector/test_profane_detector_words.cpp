#include <gtest/gtest.h>
#include "profane_detector/profane_detector.hpp"

class CleanWordTest : public testing::TestWithParam<const char*> {};

TEST_P(CleanWordTest, StaysVisible) {
    static ProfaneDetector detector({.path = "faster_profanity_data/en/profanity_wordslist.txt"});
    EXPECT_EQ(detector.censor(GetParam()), GetParam());
}

INSTANTIATE_TEST_SUITE_P(English, CleanWordTest, testing::Values(
    "hello", "cat", "dad", "pot", "pots", "teen", "teens", "men", "mens", "leg", "legs"));