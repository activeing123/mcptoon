// search-first: skip=应用入口，4 行工程胶水
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    mcptoon_panel_lib::run()
}
