// Example model rules for templates/simulation.html. Copy beside your page and replace them.
// Rules check the story you modeled, not the rendering: write each one from source code, tests, or
// documentation, so a wrong frame fails here before a reader sees it.
// Run: node <skill>/scripts/simulation.mjs verify page.html --rules page.rules.mjs
//
// Each rule's test receives { data, frame, index, version, state, previous, states } once per frame and
// version. `previous` is the same version's state in the prior frame, or undefined on the first frame.
// Return true when the rule holds, or a string explaining what is wrong.

const text = (value) => (typeof value === "object" && value !== null ? value.text : value);

export default [
  {
    name: "The saved count never goes down",
    test: ({ state, previous }) =>
      !previous || Number(text(state.saved)) >= Number(text(previous.saved)) || `count dropped from ${text(previous.saved)} to ${text(state.saved)}`,
  },
  {
    name: "Updates counted equals the saved count minus its starting value of 5",
    test: ({ state }) => {
      const counted = Number(text(state.counted).split(" ")[0]);
      return counted === Number(text(state.saved)) - 5 || `count ${text(state.saved)} but ${counted} updates counted`;
    },
  },
];
