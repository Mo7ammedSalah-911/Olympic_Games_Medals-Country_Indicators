"""Building blocks for the dashboard: cards, charts, filters and layout.

Deliberately empty of imports: Streamlit's file watcher can clear one submodule
while the package object is still cached, and a package ``__init__`` that imports
its own submodules turns that into ``KeyError: 'components.layout'`` on the next
rerun. Import the submodules you need directly.
"""
