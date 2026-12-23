#include <gtest/gtest.h>

#include <filesystem>
#include <fstream>
#include <string>
#include <unordered_set>

#include "censor_words_loader/censor_words_loader.hpp"

class CensorWordsLoaderTest : public ::testing::Test {
protected:
    CensorWordsLoader loader;
};

TEST_F(CensorWordsLoaderTest, WordsNormalizedLikeInput) {
    std::filesystem::path path = std::filesystem::temp_directory_path() / "censor_words_loader_test.txt";
    std::ofstream(path) << "Сука\npédé\nFUCK\narse-licking\n";
    std::unordered_set<std::string> words = loader.load_file(path.string());
    std::filesystem::remove(path);
    std::unordered_set<std::string> expected = {"cyka", "pede", "fuck", "arse licking"};
    EXPECT_EQ(words, expected);
}
