// Rules for the fictional count model, not claims about a production system.
const text = value => typeof value === "object" && value !== null ? value.text : value;

export default [
  {
    name: "The saved count never goes down",
    test: ({ state, previous }) =>
      !previous || Number(text(state.saved)) >= Number(text(previous.saved)) ||
      `count dropped from ${text(previous.saved)} to ${text(state.saved)}`,
  },
  {
    name: "Effective updates equal the saved count minus the initial count",
    test: ({ state }) =>
      Number(text(state.counted).split(" ")[0]) === Number(text(state.saved)) - 5 ||
      `count ${text(state.saved)} disagrees with ${text(state.counted)} counted`,
  },
  {
    name: "The final frame exposes the lost update and the successful retry",
    test: ({ frame, version, state }) =>
      frame.id !== "result" ||
      text(state.saved) === (version.id === "before" ? "6" : "7") ||
      `unexpected final count: ${text(state.saved)}`,
  },
];
