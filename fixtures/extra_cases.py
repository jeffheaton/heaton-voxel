"""Specialized block and item fields exercised by both library implementations."""

from heaton_voxel.blocks import BlockState
from heaton_voxel.snbt import parse_snbt


def extra_cases():
    """State, block entity or item snapshot and changed fields."""
    cases = [
        ("lectern[facing=south,has_book=true,powered=false]",
         '{Book:{id:"minecraft:written_book",count:1,components:{"minecraft:written_book_content":'
         '{author:"Alex",title:{raw:"Diary",filtered:"D"},pages:[{raw:"Day 1"},'
         '{raw:{text:"Day 2",bold:1b}}]}}},Page:0}',
         {"author": "Sam", "title": "Updated diary", "open_page": "2"}),
        ("written_book",
         '{id:"minecraft:written_book",count:1,components:{"minecraft:written_book_content":'
         '{author:"Sam",title:{raw:"Memo"},pages:[{raw:"Page one",filtered:"Revised"}]}}}',
         {"title": "To do"}),
        ("decorated_pot[facing=north]",
         '{sherds:{front:{id:"minecraft:heart_pottery_sherd",count:1}},'
         'item:{id:"minecraft:diamond",count:3}}',
         {"left": "minecraft:archer_pottery_sherd", "back": "minecraft:flow_pottery_sherd"}),
        ("jukebox[has_record=false]", '{ticks_since_song_started:45L,playlist_position:1}',
         {"record": "minecraft:music_disc_cat"}),
        ("bee_nest[facing=east,honey_level=1]",
         '{bees:[{entity_data:{id:"minecraft:bee",Age:-100},ticks_in_hive:90,min_ticks_in_hive:600}]}',
         {"honey": "4", "bees": "3"}),
        ("structure_block[mode=load]", '{name:"test:cabin",mode:"LOAD",powered:1b}',
         {"mode": "save", "posX": "-4", "sizeY": "48", "rotation": "clockwise_90",
          "showair": "true", "mirror": "front_back", "seed": "4294967297", "integrity": "0.75"}),
        ("written_book", '{id:written_book,count:1,components:{written_book_content:'
         '{author:"Sam",title:{raw:"Memo"},pages:[{raw:"One",filtered:"Two"}]}}}',
         {"author": "Alex"}),
    ]
    return [(BlockState.parse("minecraft:" + block), parse_snbt(tag), changes)
            for block, tag, changes in cases]
