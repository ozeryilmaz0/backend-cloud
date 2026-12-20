/**
 * semantic-release configuration.
 *
 * - Conventional Commits decide the next version
 *   (fix -> patch X.Y.Z+1, feat -> minor X.Y+1.0, breaking -> major X+1.0.0).
 * - CHANGELOG.md is generated, VERSION is bumped by publish/bump_version.py and
 *   both files are committed back to main with "[skip ci]".
 * - A git tag (vX.Y.Z) and a GitHub Release are created.
 */

const presetConfig = {
  types: [
    { type: "feat", section: "Features" },
    { type: "fix", section: "Bug Fixes" },
    { type: "perf", section: "Performance Improvements" },
    { type: "revert", section: "Reverts" },
    { type: "docs", section: "Documentation", hidden: true },
    { type: "style", section: "Styles", hidden: true },
    { type: "chore", section: "Miscellaneous Chores", hidden: true },
    { type: "refactor", section: "Code Refactoring", hidden: true },
    { type: "test", section: "Tests", hidden: true },
    { type: "build", section: "Build System", hidden: true },
    { type: "ci", section: "Continuous Integration", hidden: true },
  ],
};

module.exports = {
  branches: ["main"],
  tagFormat: "v${version}",
  plugins: [
    ["@semantic-release/commit-analyzer", { preset: "conventionalcommits" }],
    ["@semantic-release/release-notes-generator", { preset: "conventionalcommits", presetConfig }],
    ["@semantic-release/changelog", { changelogFile: "CHANGELOG.md", changelogTitle: "# Changelog" }],
    // Write the new version into the VERSION file (read by GET /version/ and the CD workflow).
    ["@semantic-release/exec", { prepareCmd: "python publish/bump_version.py ${nextRelease.version}" }],
    // Commit CHANGELOG.md and VERSION back to main; "[skip ci]" prevents a release loop.
    [
      "@semantic-release/git",
      {
        assets: ["CHANGELOG.md", "VERSION"],
        message: "chore(release): ${nextRelease.version} [skip ci]\n\n${nextRelease.notes}",
      },
    ],
    "@semantic-release/github",
  ],
};
