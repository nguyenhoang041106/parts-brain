"""The tables that Obsidian shows. They are written once, beside the first part and the first parts list, and never touched again."""
TABLE = '''filters:
  and:
    - 'file.inFolder("FOLDER")'
    - 'file.hasTag("part")'
properties:
  file.name:
    displayName: Part
  note.kind:
    displayName: Kind
  note.have:
    displayName: Have
  note.places:
    displayName: Places
  note.projects:
    displayName: Projects
  note.datasheet:
    displayName: Datasheet
  note.counted:
    displayName: Counted
views:
  - type: table
    name: All parts
    groupBy:
      property: note.kind
      direction: ASC
    order:
      - file.name
      - note.have
      - note.places
      - note.projects
      - note.datasheet
      - note.counted
    sort:
      - property: file.name
        direction: ASC
  - type: table
    name: By place
    groupBy:
      property: note.places
      direction: ASC
    order:
      - file.name
      - note.have
      - note.kind
      - note.counted
    sort:
      - property: file.name
        direction: ASC
  - type: table
    name: By project
    filters:
      and:
        - '!note.projects.isEmpty()'
    groupBy:
      property: note.projects
      direction: ASC
    order:
      - file.name
      - note.have
      - note.places
    sort:
      - property: file.name
        direction: ASC
  - type: table
    name: Not counted yet
    filters:
      and:
        - 'note.have.isEmpty()'
    order:
      - file.name
      - note.kind
      - note.places
      - note.projects
    sort:
      - property: file.name
        direction: ASC
'''

MISSING = '''filters:
  and:
    - 'file.inFolder("FOLDER")'
    - 'file.hasTag("parts-list")'
properties:
  note.project:
    displayName: Project
  note.missing:
    displayName: Missing
  note.to_check:
    displayName: To check
  note.boards:
    displayName: Boards
  note.built:
    displayName: Built
  note.updated:
    displayName: Updated
  file.name:
    displayName: Parts list
views:
  - type: table
    name: Not built yet
    filters:
      and:
        - 'note.built != true'
    order:
      - note.project
      - note.missing
      - note.to_check
      - note.boards
      - note.built
      - note.updated
      - file.name
  - type: table
    name: All projects
    order:
      - note.project
      - note.boards
      - note.built
      - note.missing
      - file.name
'''
