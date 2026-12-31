"""The table that Obsidian shows. It is written once, beside the first part, and never touched again."""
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
