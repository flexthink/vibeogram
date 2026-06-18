# Vibeogram

## Purpose
The purpose of this application is to vibe-code diagrams interactively using agentic AI, such as OpenAI Codex. Diagram creation is iterative and interactive.

An abstraction layer will provide support for multiple agents, with OpenAI Codex as the reference implementation. The Codex CLI.

The Codex API will use codex exec and will be stateless - no need for conversation support. There is no need to implement authentication wrappers given that one can set up the environment to auto-login

## User Interface
The interface will have the following layout:
* Left: 
  - A dropdown to select a diagram
  - A button next to the dropdown to create a new diagram by opening a name prompt dialog
  - A button next to the dropdown to delete the selected diagram with a confirmation dialog
  - Diagram source
* Right:
  - The rendered diagram
  - A scrollable preview area that shows scrollbars when the diagram does not fit
  - Zoom controls with magnifying glass buttons
  - Buttons to download the rendered diagram as `.svg` or `.png`
* Bottom
  - Multiline chat with the agent

The user should be allowed to
* Vibe-create diagrams
* Create new diagrams from a Hello World boilerplate
* Vibe-edit diagrams
* Delete diagrams after confirming the destructive action
* Manually edit and display the results
* Pan large rendered diagrams with visible scrollbars and zoom the preview
* Download rendered diagrams as SVG or PNG files

## Diagramming language
The application will use D2

# Frontend Stack
The application will use Python and the Streamlit library.
