# patches for the Secrets of the Pyramid of Light game

BYTES_PER_ROW = 16
OUT_OF_RANGE_CHAR = '`'

XORed_LINE_TERM = b'\x8d'
END_GAME_DB = 0x866f

START_GAME_VARS = 0x8900  # Seen vars between $8900 - $8a57, e.g. $8953 has the current room number


def extend_display_bytes(n):
    return ((n + BYTES_PER_ROW - 1) // BYTES_PER_ROW) * BYTES_PER_ROW


def b(x):
    return x[0] if isinstance(x, (bytes, bytearray)) else x


# convert mixed-case ascii into mixed-case game text
def ascii_to_game_text(byte):
    if b(byte) == b(XORed_LINE_TERM):
        return byte
    
    if b(byte) == b(0x00):
        return byte

    # ASCII a-z -> PETSCII a-z
    if 97 <= byte <= 122:
        return byte - 32

    # ASCII A-Z -> PETSCII A-Z (the upper upper case version, +96 above the upper)
    if 65 <= byte <= 90:
        return byte + 128

    if 123 <= byte <= 126:
        return byte + 96

    # Digits, punctuation, space
    if 32 <= byte <= 126:
        return byte

    exit("Error: unexpected byte: $%02X" % byte)


# convert mixed-case game text into mixed-case ascii
def game_text_to_ascii(byte):
    # PETSCII a-z -> ASCII a-z
    if 65 <= byte <= 90:
        return chr(byte + 32)

    if 192 <= byte <= 223:  # if petscii upper upper case (+96 above normal upper case)
        b = byte - 96
        if 97 <= b <= 122:
            b -= 32
        if 32 <= b <= 126:
            return chr(b)

    # Digits, punctuation, space
    if 32 <= byte <= 126:
        return chr(byte)

    return OUT_OF_RANGE_CHAR


def dump(data, start_addr, end_addr, base_addr=0x0000):
    start_offset = start_addr - base_addr
    end_offset = end_addr - base_addr
    segment = data[start_offset:end_offset]

    for offset in range(0, len(segment), BYTES_PER_ROW):
        original = segment[offset:offset + BYTES_PER_ROW]
        xored = [byte ^ 0xff for byte in original]

        orig_hex = " ".join(f"{b:02X}" for b in original)
        orig_hex = f"{orig_hex:<47}"

        text = "".join(game_text_to_ascii(b) for b in xored)
        text = f"{text:<16}"

        xor_hex = " ".join(f"{b:02X}" for b in xored)

        print(
            f"{start_addr + offset:08X}  "
            f"{orig_hex}  "
            f"|{text}|  "
            f"{xor_hex}"
        )


def show_context(data, base_addr, offset, new_text):
    start_addr = offset - 8
    end_addr = offset + len(new_text)
    end_addr = start_addr + extend_display_bytes(end_addr - start_addr + 1)

    dump(data, start_addr, end_addr, base_addr)
    print() 


def write_text(data, base_addr, offset, new_text, show_before_after=False):
    extend_data_if_needed(data, base_addr, offset, new_text)

    if show_before_after:
        show_context(data, base_addr, offset, new_text)

    if isinstance(new_text, str):
        converted = [ascii_to_game_text(ord(c)) for c in new_text]
    else:
        converted = [ascii_to_game_text(int(c)) for c in new_text]
    for i, val in enumerate(converted):
        data[offset - base_addr + i] = val ^ 0xff

    if show_before_after:
        show_context(data, base_addr, offset, new_text)
        print("-----\n")


# lo, hi bytes to 16-bit address
def bytes_to_addr(lo, hi):
    return lo | (hi << 8)


# 16-bit address to lo, hi bytes
def addr_to_bytes(addr):
    return bytearray([addr & 0xff, (addr >> 8) & 0xff])


def normalize_byte_types(bytes_input):
    if isinstance(bytes_input, (bytes, bytearray)):
        return bytes_input
    return [int(val) for val in bytes_input]


def extend_data_if_needed(data, base_addr, offset, bytes_to_write):
    start_index = offset - base_addr
    end_index = start_index + len(bytes_to_write)

    if end_index > len(data):
        data.extend(b'\x00' * (end_index - len(data))) 


# code to write bytes or a bytearray at a given starting location in data (+ base_addr)
def write_bytes(data, base_addr, offset, bytes_to_write, show_before_after=False):
    extend_data_if_needed(data, base_addr, offset, bytes_to_write)
    
    if show_before_after:
        show_context(data, base_addr, offset, bytes_to_write)

    bytes_to_write = normalize_byte_types(bytes_to_write)
    for i, val in enumerate(bytes_to_write):
        data[offset - base_addr + i] = val

    if show_before_after:
        show_context(data, base_addr, offset, bytes_to_write)
        print("-----\n")


def get_next_free_mem_loc(current, data):
    current += len(data)
    if current >= START_GAME_VARS:
        exit("ERROR: mod extensions overran game variable storage")
    return current


# Fix typos and misspellings (while preserving the author's chosen mix of UK and
# American spelling)
def fix_typos_spelling(data, base_address, next_free_mem):
    # Changes made to the game's location table (starting at $2195) and message table
    #  (starting at $40b9)

    # fix typo in location 6: 'are you enter this room. On{cr}' ->
    # 'as you enter this room. On {cr}', same length
    write_text(data, base_address, 0x2aac, b'as you enter this room. On ' + XORed_LINE_TERM,
                show_before_after = True)

    # fix spelling in location 27: 'enought light{cr}' -> 'enough light {cr}', same length
    write_text(data, base_address, 0x2fef, b'enough light ' + XORed_LINE_TERM,
               show_before_after = True)

    # fix typo in location 28: 'on' -> 'of', same length
    write_text(data, base_address, 0x31c6, b'of', show_before_after = True)

    # fix spelling in message 23: 'kindergarden' -> 'kindergarten', same length
    write_text(data, base_address, 0x4bee, "kindergarten", show_before_after = True)

    # fix spelling in message 84: 'triary' -> 'trinary', same length (word larger,
    # but line terminator now not necessary)
    write_text(data, base_address, 0x6350, "trinary star system in",
               show_before_after = True)

    # fix spelling in message 95, 103, and 104: 'eminates' -> 'emanates', same length
    write_text(data, base_address, 0x65cf, "emanates", show_before_after = True)
    write_text(data, base_address, 0x68c6, "emanates", show_before_after = True)
    write_text(data, base_address, 0x68f8, "emanates", show_before_after = True)

    # fix typo in message 50: 'SE' -> 'NW', same length
    write_text(data, base_address, 0x549d, "NW", show_before_after = True)

    # fix typo in location 9: ' on' -> ', one', new len 265 bytes
    # append patch to end of game db file
    loc_9_desc_addr_off = 0x2d2e
    write_bytes(data, base_address, 0x4079, addr_to_bytes(next_free_mem),
                show_before_after = True)
    text = b'This rather large room contains four' + XORed_LINE_TERM + \
           b'large machines, one set into each' + XORed_LINE_TERM + \
           b'corner. Each machine has a label written' + \
           b'in an ancient Aztec dialect' + XORed_LINE_TERM + XORed_LINE_TERM + \
           b'You have noticed a faint humming in the' + XORed_LINE_TERM + \
           b'background since you entered this area.' + XORed_LINE_TERM + \
           b'There are exits to the west, east and' + XORed_LINE_TERM + \
           b'south'+ XORed_LINE_TERM + b'\x00'
    write_text(data, base_address, next_free_mem, text, show_before_after = True)
    next_free_mem = get_next_free_mem_loc(next_free_mem, text)

    # fix spelling in message 44: 'eery' -> 'eerie', new len 131 bytes
    # put this in the space left by the loc 9 description we moved
    write_bytes(data, base_address, 0x7eab, addr_to_bytes(loc_9_desc_addr_off),
                show_before_after = True)
    text = b'You see an eerie red glow fill the' + XORed_LINE_TERM + \
           b'northern passageway and hear a low' + XORed_LINE_TERM + \
           b'rumble! Obviously, something strange' + XORed_LINE_TERM + \
           b'is happening out there.' + b'\x00'
    write_text(data, base_address, loc_9_desc_addr_off, text, show_before_after = True)
    loc_9_desc_addr_off += len(text)

    # fix typo in message 131: 'nativesstill' -> 'natives{cr}still', new len 128 bytes
    # there's still room in the space left by the loc 9 description we moved
    write_bytes(data, base_address, 0x7f59, addr_to_bytes(loc_9_desc_addr_off), show_before_after = True)
    text = b'The altar is covered with fresh and old' + XORed_LINE_TERM + \
           b'dried up blood. Apparently, the natives' + XORed_LINE_TERM + \
           b'still sacrifice living things. Be very' + XORed_LINE_TERM + \
           b'careful.' + b'\x00'
    write_text(data, base_address, loc_9_desc_addr_off, text, show_before_after = True)
    loc_9_desc_addr_off += len(text)  # only 6 bytes left here

    # fix typo in location 39: 'habitants' -> 'inhabitants', new len 349 bytes
    # append patch to end of game db file
    loc_39_desc_addr_off = 0x3e3b
    write_bytes(data, base_address, 0x40b5, addr_to_bytes(next_free_mem),
                show_before_after = True)
    text = b'You are now inside the spaceship. The' + XORed_LINE_TERM + \
           b'ship is only large enough to service two' + \
           b'inhabitants. There are two console seats' + \
           b'by the main controls and two cylindrical' + \
           b'chambers behind them. Each chamber is' + XORed_LINE_TERM + \
           b'made up of two halves, one half is' + XORed_LINE_TERM + \
           b'stationary (attached to the ground) and' + XORed_LINE_TERM + \
           b'the other is clear and movable by a' + XORed_LINE_TERM + \
           b'hinge that is attached to the fixed' + XORed_LINE_TERM + \
           b'half.' + b'\x00'
    write_text(data, base_address, next_free_mem, text, show_before_after = True)
    next_free_mem = get_next_free_mem_loc(next_free_mem, text)

    # fix spelling: 'stablized' -> 'stabilized', new len 82 bytes 
    # put this in the space left by the loc 39 description we moved
    write_bytes(data, base_address, 0x7f19, addr_to_bytes(loc_39_desc_addr_off),
                show_before_after = True)
    text = b'The screen shows a slowly flashing' + XORed_LINE_TERM + \
           b'yellow light and the pointers have' + XORed_LINE_TERM + \
           b'stabilized.' + b'\x00'
    write_text(data, base_address, loc_39_desc_addr_off, text, show_before_after = True)
    loc_39_desc_addr_off += len(text) # 267 bytes left here

    return data, next_free_mem


def fix_game_bugs(data, base_address, next_free_mem):
    # Bug 1: PUT CUBE into the square indentation in the spaceship door when the
    # vehicle machine (elsewhere) is unpowered results in "The spacesuit is now lying
    # on the beautiful altar".  This is an off-by-one value bug.  It happens with
    # LAY/PUT CUBE (synonyms for word 122), but not with INSERT (word 114). 
    # So we'll change message 48 to message 49 ("Nothing happens.") as was done with
    # the parallel INSERT logic.
    write_bytes(data, base_address, 0x12b2, b'\x31', show_before_after = True) 

    # Bug 2: If the vehicle machine is powered on, the spaceship door will open at the
    # moment the cube is inserted into the door.  It won't open if the cube is inserted
    # and then the power is turned on.  This means you may need to remove the cube
    # and try again.  There is code specifically for removing the cube from the
    # unpowered spaceship, but it is unreachable due to a response-order bug.
    # To put the cube in before the spaceship is powered makes the game unwinnable.
    
    # Need to swap these two bytecode pointers
    # - $1598 64 36 35 0B: GET CUBE, bytecode at $0b35
    # - $159c 64 36 3C 0B: GET CUBE, bytecode at $0b3c
    # Code at $0b35 will get the cube if it's in the room, and performs an OK (which stops
    # response executions, meaning that the GET CUBE at $0b3c will not also be evaluated).
    # Code at $0b3c needs to be evaluated first, as its GET CUBE logic is specific to the
    # outside spaceship location.  If the the cube-in-door object is present, it destroys
    # that object and recreates the cube object, puts the cube in the player's inventory,
    # then performs an OK.
    write_bytes(data, base_address, 0x159a, addr_to_bytes(0x0b3c), show_before_after = True) 
    write_bytes(data, base_address, 0x159e, addr_to_bytes(0x0b35), show_before_after = True) 


    # TODO: replace GET KEY with DROP BAR, two birds with one stone

    # Fix bugs 3 and 4 at the same time.
    #
    # Bug 3:  Remove the GET KEY functionality
    # It appears that KEY was going to be a synonym for CUBE (the CUBE key that opens the
    # spaceship), but the logic wasn't finished or tested.
    # Because of an off-by-one value bug, if you type TAKE KEY outside the spaceship, the
    # door gets put in your inventory, described as "A door on the side of the ship.".
    # This circumvents the puzzle if the door (which must be referred to as KEY) is
    # dropped in a different room.
    #
    # Bug 4:  DROP BAR logic was never implemented
    # We'll fix both of these by simply replacing the GET KEY logic with new
    # DROP BAR logic.
    #
    # 15a0: 64 37 (GET KEY) -> 65 34 (DROP BAR)
    write_bytes(data, base_address, 0x15a0, b'\x65\x34', show_before_after = True)
    # 0b4b: 0C 07 (NOTZERO flag7) FF 14 20 (GET 32) 05 (OK) FF
    #    -> FF 15 1C (DROP 28) 05 (OK) FF FF FF    
    write_bytes(data, base_address, 0x0b4b, b'\xff\x15\x1c\x05\xff\xff', show_before_after = True)

    # Bug 5:  When retrieving the handle from the preparation machine, you have to
    # type "TAKE HANDLE" twice (the first time it says "You don't have it", and the
    # second time it says "Done.").
    # This is because after the GET STIC bytecode SWAPs 1b (lever in machine) with 06 (stick),
    # it then performs a DROP 1b (a NOP because it's not there) which should have been a GET 06.
    write_bytes(data, base_address, 0x0a6a, b'\x14\x06', show_before_after = True)

    # Bug 6:  In a non-dark environment, EXAMINE STICK will say "You see nothing special" twice
    # in a row.
    # This is because there is a duplicate implementation of EXAMINE STICK at $16a8 and $16ac,
    # having conditions flag 7 not zero and item 6 carried, and with action message 0.  Both get
    # evaluated, since those definitions don't exit the table evaluation and continue to look for
    # player input matches.
    # To improve this, a solution is to replace the message 0 bytecode action in the 2nd EXAMINE
    # STICK (at $0d7d) with a DONE ($04) then an $FF which indicates the end of the actions.
    write_bytes(data, base_address, 0x0d7d, b'\x04\xff', show_before_after = True)  

    return data, next_free_mem


def add_improvements(data, base_address, next_free_mem):
    # The game contains a "spaceship".  When inside, "LEAVE" leaves the spaceship (so
    # does "LEAVE SPACESHIP" and "LEAVE SHIP").  When outside, only "ENTER SHIP" works
    # (not "ENTER", or "ENTER SPACESHIP").  This slowed me down when playing, so when
    # outside the spaceship, let's change to a noun wildcard with ENTER (as was done
    # with LEAVE).  Changes made in the game's response table (starting at $1474).
    
    # change ENTE SHIP to ENTE * when door present
    write_bytes(data, base_address, 0x1949, b'\xff', show_before_after = True) 

    # change ENTE SHIP to ENTE * when door absent
    write_bytes(data, base_address, 0x194d, b'\xff', show_before_after = True)                                                                                               

    return data, next_free_mem


def patch_game_bytes(data, base_address):
    data, next_free_mem = fix_typos_spelling(data, base_address, END_GAME_DB + 1)
    data, next_free_mem = fix_game_bugs(data, base_address, next_free_mem)
    data, next_free_mem = add_improvements(data, base_address, next_free_mem)

    return data


if __name__ == "__main__":
    input_path = r'bpyramid of ligh.prg'

    with open(input_path, "rb") as infile:
        data = infile.read()

    base_address = bytes_to_addr(data[0], data[1])
    orig_len = len(data)
    data = bytearray(data[2:])  # Skip load address

    data = patch_game_bytes(data, base_address)

    # save new game file
    output_path = input_path + ".mod"
    data = addr_to_bytes(base_address) + data
    with open(output_path, "wb") as outfile:
        outfile.write(data)
    print("wrote %s (%d bytes longer than original, %d byte left at end)\n" 
          % (output_path, len(data) - orig_len,
             START_GAME_VARS - base_address - len(data)))


'''
Generated with
   dump(data, base_address, base_address + len(data), base_address); exit("end of file dump")

00000800  00 01 00 00 04 29 29 A2 23 74 14 3C 1B 43 21 67  |.....VV]|..C..~.|  FF FE FF FF FB D6 D6 5D DC 8B EB C3 E4 BC DE 98
00000810  40 53 7E 3F 82 56 83 A8 83 46 86 70 86 FF 88 00  |...`}.|w|.Y.Y.W.|  BF AC 81 C0 7D A9 7C 57 7C B9 79 8F 79 00 77 FF
00000820  02 0C 07 0B 05 FF 12 08 09 0A 03 FF 00 02 0B 07  |................|  FD F3 F8 F4 FA 00 ED F7 F6 F5 FC 00 FF FD F4 F8
00000830  0B 05 FF 12 16 09 0A 03 FF 00 02 0C 05 FF 11 03  |................|  F4 FA 00 ED E9 F6 F5 FC 00 FF FD F3 FA 00 EE FC
00000840  01 FF 00 03 FF 12 23 06 11 04 1D 1E 0A 01 FF 00  |......|.........|  FE 00 FF FC 00 ED DC F9 EE FB E2 E1 F5 FE 00 FF
00000850  04 0C 07 FF 1C 00 11 26 01 FF 00 23 FF 1C 00 11  |.......Y...|....|  FB F3 F8 00 E3 FF EE D9 FE 00 FF DC 00 E3 FF EE
00000860  1C 01 FF 00 1B FF 1B 00 11 1E 01 FF 00 26 FF 1B  |.............Y..|  E3 FE 00 FF E4 00 E4 FF EE E1 FE 00 FF D9 00 E4
00000870  00 11 04 01 FF 00 04 0C 07 FF 1C 00 11 0B 01 FF  |................|  FF EE FB FE 00 FF FB F3 F8 00 E3 FF EE F4 FE 00
00000880  00 1C FF 1B 00 11 23 01 FF 00 04 0C 07 0B 06 FF  |......|.........|  FF E3 00 E4 FF EE DC FE 00 FF FB F3 F8 F4 F9 00
00000890  12 1C FF 00 04 0C 06 FF 17 13 11 05 1C 00 18 14  |................|  ED E3 00 FF FB F3 F9 00 E8 EC EE FA E3 FF E7 EB
000008A0  01 FF 00 05 0B 06 FF 12 1C FF 00 05 0C 06 FF 17  |................|  FE 00 FF FA F4 F9 00 ED E3 00 FF FA F3 F9 00 E8
000008B0  14 11 04 1B 00 18 13 01 FF 00 04 FF 1C 00 11 1B  |................|  EB EE FB E4 FF E7 EC FE 00 FF FB 00 E3 FF EE E4
000008C0  01 FF 00 1B FF 1B 00 11 04 01 FF 00 1E FF 1C 00  |................|  FE 00 FF E4 00 E4 FF EE FB FE 00 FF E1 00 E3 FF
000008D0  11 1B 01 FF 00 04 0C 07 FF 12 7F FF 00 02 0C 07  |................|  EE E4 FE 00 FF FB F3 F8 00 ED 80 00 FF FD F3 F8
000008E0  FF 12 81 FF 00 01 0B 0C FF 12 01 FF 00 01 0C 0C  |..~.............|  00 ED 7E 00 FF FE F4 F3 00 ED FE 00 FF FE F3 F3
000008F0  FF 11 02 1C 0C 1C 05 12 0A 06 1B 00 01 FF 00 02  |................|  00 EE FD E3 F3 E3 FA ED F5 F9 E4 FF FE 00 FF FD
00000900  0C 07 0B 05 FF 12 08 09 0A 03 FF 00 02 0B 07 0B  |................|  F3 F8 F4 FA 00 ED F7 F6 F5 FC 00 FF FD F4 F8 F4
00000910  05 FF 12 16 09 0A 03 FF 00 02 0C 05 FF 11 03 01  |................|  FA 00 ED E9 F6 F5 FC 00 FF FD F3 FA 00 EE FC FE
00000920  FF 00 03 0C 07 FF 12 23 06 11 04 1D 1E 0A 01 FF  |.......|........|  00 FF FC F3 F8 00 ED DC F9 EE FB E2 E1 F5 FE 00
00000930  00 0B FF 1B 00 11 04 01 FF 0D 0B FF FF 12 14 04  |................|  FF F4 00 E4 FF EE FB FE 00 F2 F4 00 00 ED EB FB
00000940  FF 04 00 FF 12 0E FF 08 04 FF 12 0F 19 04 00 FF  |................|  00 FB FF 00 ED F1 00 F7 FB 00 ED F0 E6 FB FF 00
00000950  04 04 FF 12 10 FF 08 00 FF 12 11 19 00 04 FF 00  |................|  FB FB 00 ED EF 00 F7 FF 00 ED EE E6 FF FB 00 FF
00000960  25 0C 07 0B 10 FF 1F 10 0A 12 2B 12 37 04 FF 00  |Z.........T.H...|  DA F3 F8 F4 EF 00 E0 EF F5 ED D4 ED C8 FB 00 FF
00000970  25 0C 07 0C 10 FF 12 0E FF 00 25 0C 07 0D 10 0A  |Z.........Z.....|  DA F3 F8 F3 EF 00 ED F1 00 FF DA F3 F8 F2 EF F5
00000980  FF 1C 10 12 2B 12 36 04 FF 00 25 0C 07 0B 10 FF  |....T.I...Z.....|  00 E3 EF ED D4 ED C9 FB 00 FF DA F3 F8 F4 EF 00
00000990  12 10 FF 00 25 0C 07 0E 10 0A FF 12 31 FF 00 25  |....Z.......N..Z|  ED EF 00 FF DA F3 F8 F1 EF F5 00 ED CE 00 FF DA
000009A0  0C 07 0B 11 FF 1F 11 0A 12 2B 12 37 04 FF 00 25  |.........T.H...Z|  F3 F8 F4 EE 00 E0 EE F5 ED D4 ED C8 FB 00 FF DA
000009B0  0C 07 0C 11 FF 12 0E FF 00 25 0C 07 0B 19 0C 11  |.........Z......|  F3 F8 F3 EE 00 ED F1 00 FF DA F3 F8 F4 E6 F3 EE
000009C0  FF 1C 11 12 2B 12 36 04 FF 00 25 0C 07 0B 11 FF  |....T.I...Z.....|  00 E3 EE ED D4 ED C9 FB 00 FF DA F3 F8 F4 EE 00
000009D0  12 10 FF 00 25 0C 07 0C 19 FF 12 31 FF 00 25 0C  |....Z......N..Z.|  ED EF 00 FF DA F3 F8 F3 E6 00 ED CE 00 FF DA F3
000009E0  07 0B 0F FF 1F 0F 0A 12 2B 12 37 04 FF 00 25 0C  |........T.H...Z.|  F8 F4 F0 00 E0 F0 F5 ED D4 ED C8 FB 00 FF DA F3
000009F0  07 0C 0F FF 12 0E FF 00 25 0C 07 0C 0F FF 1C 0F  |........Z.......|  F8 F3 F0 00 ED F1 00 FF DA F3 F8 F3 F0 00 E3 F0
00000A00  12 2B 12 36 04 FF 00 25 0C 07 0B 0F FF 12 10 FF  |.T.I...Z........|  ED D4 ED C9 FB 00 FF DA F3 F8 F4 F0 00 ED EF 00
00000A10  00 25 0C 07 0B 12 FF 1F 12 0D 12 2B 12 37 04 FF  |.Z.........T.H..|  FF DA F3 F8 F4 ED 00 E0 ED F2 ED D4 ED C8 FB 00
00000A20  00 25 0C 07 0C 12 FF 12 0E FF 00 25 0C 07 0C 12  |.Z.........Z....|  FF DA F3 F8 F3 ED 00 ED F1 00 FF DA F3 F8 F3 ED
00000A30  FF 1C 12 12 2B 12 36 04 FF 00 25 0C 07 0B 12 FF  |....T.I...Z.....|  00 E3 ED ED D4 ED C9 FB 00 FF DA F3 F8 F4 ED 00
00000A40  12 10 FF 00 01 FF 12 02 12 19 1B 0C 1F 1E 0A FF  |................|  ED EF 00 FF FE 00 ED FD ED E6 E4 F3 E0 E1 F5 00
00000A50  FF 14 05 12 07 09 0A 03 FF 01 08 0C 07 FF 14 06  |................|  00 EB FA ED F8 F6 F5 FC 00 FE F7 F3 F8 00 EB F9
00000A60  05 FF 00 08 04 1B FF 19 1B 06 15 1B 05 FF 00 08  |................|  FA 00 FF F7 FB E4 00 E6 E4 F9 EA E4 FA 00 FF F7
00000A70  04 06 FF 14 06 05 FF 0C 07 04 0D FF 18 07 14 07  |................|  FB F9 00 EB F9 FA 00 F3 F8 FB F2 00 E7 F8 EB F8
00000A80  19 0D 0E 05 FF 0C 07 04 0A FF 12 A1 04 FF 0C 07  |...........^....|  E6 F2 F1 FA 00 F3 F8 FB F5 00 ED 5E FB 00 F3 F8
00000A90  FF 14 07 05 FF 0C 07 FF 14 08 05 FF 02 03 03 06  |................|  00 EB F8 FA 00 F3 F8 00 EB F7 FA 00 FD FC FC F9
00000AA0  0C 07 0B 06 FF 12 98 FF 02 03 03 06 0C 07 0C 06  |......G.........|  F3 F8 F4 F9 00 ED 67 00 FD FC FC F9 F3 F8 F3 F9
00000AB0  FF 14 11 FF 0C 07 FF 14 19 05 FF 0C 07 04 17 FF  |................|  00 EB EE 00 F3 F8 00 EB E6 FA 00 F3 F8 FB E8 00
00000AC0  14 17 05 FF 0C 07 04 16 FF 19 16 17 14 17 05 FF  |................|  EB E8 FA 00 F3 F8 FB E9 00 E6 E9 E8 EB E8 FA 00
00000AD0  0C 07 04 18 FF 19 18 17 14 17 05 FF 00 0A 0C 07  |................|  F3 F8 FB E7 00 E6 E7 E8 EB E8 FA 00 FF F5 F3 F8
00000AE0  FF 12 3E FF 0C 07 04 0C FF 12 1F FF 0C 07 04 0D  |..A.............|  00 ED C1 00 F3 F8 FB F3 00 ED E0 00 F3 F8 FB F2
00000AF0  FF 17 0D 12 24 FF 0C 07 04 0E FF 17 0E 12 25 FF  |....{.........Z.|  00 E8 F2 ED DB 00 F3 F8 FB F1 00 E8 F1 ED DA 00
00000B00  0C 07 FF 14 1A 05 FF 00 0A 0C 07 0D 13 0A FF 1D  |................|  F3 F8 00 EB E5 FA 00 FF F5 F3 F8 F2 EC F5 00 E2
00000B10  13 0A 1D 1E 0F FF 0C 07 0D 13 14 FF 14 1C 05 FF  |................|  EC F5 E2 E1 F0 00 F3 F8 F2 EC EB 00 EB E3 FA 00
00000B20  00 0A 0C 07 FF 12 42 FF 00 1A 0C 07 04 1E FF 12  |................|  FF F5 F3 F8 00 ED BD 00 FF E5 F3 F8 FB E1 00 ED
00000B30  4A 09 0A 03 FF 0C 07 FF 14 1F 05 FF 00 28 0C 07  |.............W..|  B5 F6 F5 FC 00 F3 F8 00 EB E0 FA 00 FF D7 F3 F8
00000B40  04 26 FF 17 26 18 1F 14 1F 05 FF 0C 07 FF 14 20  |.Y..Y...........|  FB D9 00 E8 D9 E7 E0 EB E0 FA 00 F3 F8 00 EB DF
00000B50  05 FF 00 1E 0C 07 04 22 FF 19 22 23 12 5D FF 0C  |.......}..}|....|  FA 00 FF E1 F3 F8 FB DD 00 E6 DD DC ED A2 00 F3
00000B60  07 04 23 FF 14 23 12 5C FF 00 24 0C 07 04 24 FF  |..|..|....{...{.|  F8 FB DC 00 EB DC ED A3 00 FF DB F3 F8 FB DB 00
00000B70  17 24 18 23 14 23 05 FF 00 1D 0C 07 04 25 FF 17  |.{.|.|.......Z..|  E8 DB E7 DC EB DC FA 00 FF E2 F3 F8 FB DA 00 E8
00000B80  25 18 23 14 23 05 FF 0C 07 FF 14 28 05 FF FF 00  |Z.|.|......W....|  DA E7 DC EB DC FA 00 F3 F8 00 EB D7 FA 00 00 FF
00000B90  FF 00 02 0B 07 FF 12 1A FF FF 15 06 05 FF FF 15  |................|  00 FF FD F4 F8 00 ED E5 00 00 EA F9 FA 00 00 EA
00000BA0  07 05 FF FF 15 08 05 FF FF 15 19 05 FF 08 17 FF  |................|  F8 FA 00 00 EA F7 FA 00 00 EA E6 FA 00 F7 E8 00
00000BB0  15 17 05 FF 06 17 FF 12 3D FF FF 15 1A 05 FF FF  |........B.......|  EA E8 FA 00 F9 E8 00 ED C2 00 00 EA E5 FA 00 00
00000BC0  15 1F 05 FF FF 15 20 05 FF 08 23 FF 15 23 05 FF  |..........|..|..|  EA E0 FA 00 00 EA DF FA 00 F7 DC 00 EA DC FA 00
00000BD0  00 27 FF 1F 19 0A FF FF 15 28 05 FF FF 13 19 05  |.X.......W......|  FF D8 00 E0 E6 F5 00 00 EA D7 FA 00 00 EC E6 FA
00000BE0  FF 07 19 07 1A FF 13 17 05 FF 06 19 FF 12 91 FF  |..............N.|  00 F8 E6 F8 E5 00 EC E8 FA 00 F9 E6 00 ED 6E 00
00000BF0  06 1A FF 12 92 FF FF 13 1A 05 FF 08 19 FF 16 19  |....M...........|  F9 E5 00 ED 6D 00 00 EC E5 FA 00 F7 E6 00 E9 E6
00000C00  05 FF 07 1A 07 19 FF 16 17 05 FF 08 17 06 19 FF  |................|  FA 00 F8 E5 F8 E6 00 E9 E8 FA 00 F7 E8 F9 E6 00
00000C10  12 91 FF 08 17 06 1A FF 12 92 FF 08 1A FF 16 1A  |.N.......M......|  ED 6E 00 F7 E8 F9 E5 00 ED 6D 00 F7 E5 00 E9 E5
00000C20  05 FF FF 00 FF FF 01 FF FF 02 09 0A 03 FF FF 0B  |................|  FA 00 00 FF 00 00 FE 00 00 FD F6 F5 FC 00 00 F4
00000C30  07 FF FF 0B 08 FF 00 01 FF 12 02 12 19 1B 0C 1F  |................|  F8 00 00 F4 F7 00 FF FE 00 ED FD ED E6 E4 F3 E0
00000C40  1E 0A FF 00 04 0C 07 0B 06 FF 12 0D 17 12 18 13  |................|  E1 F5 00 FF FB F3 F8 F4 F9 00 ED F2 E8 ED E7 EC
00000C50  1F 06 03 FF 00 08 0D 0F 0A FF 1D 0F 0A 12 2B 12  |..............T.|  E0 F9 FC 00 FF F7 F2 F0 F5 00 E2 F0 F5 ED D4 ED
00000C60  2A 04 FF 00 08 0D 0F 14 FF 1F 0F 0A 12 2B 12 29  |U............T.V|  D5 FB 00 FF F7 F2 F0 EB 00 E0 F0 F5 ED D4 ED D6
00000C70  04 FF 00 08 0B 0F FF 12 2B 12 31 FF 00 24 0C 07  |........T.N..{..|  FB 00 FF F7 F4 F0 00 ED D4 ED CE 00 FF DB F3 F8
00000C80  0B 10 FF 12 31 FF 00 24 0C 07 0D 10 1E FF 12 31  |....N..{.......N|  F4 EF 00 ED CE 00 FF DB F3 F8 F2 EF E1 00 ED CE
00000C90  FF 00 24 0C 07 0D 10 14 FF 1F 10 1E 12 69 FF 00  |..{.............|  00 FF DB F3 F8 F2 EF EB 00 E0 EF E1 ED 96 00 FF
00000CA0  24 0C 07 0D 10 0A 0B 16 FF 1F 10 14 12 67 FF 00  |{...............|  DB F3 F8 F2 EF F5 F4 E9 00 E0 EF EB ED 98 00 FF
00000CB0  24 0C 07 0D 10 0A 0D 16 0A FF 1F 16 14 1F 10 14  |{...............|  DB F3 F8 F2 EF F5 F2 E9 F5 00 E0 E9 EB E0 EF EB
00000CC0  1D 1E 23 12 68 FF 00 21 FF 12 99 FF 00 22 FF 12  |..|....~..F..}..|  E2 E1 DC ED 97 00 FF DE 00 ED 66 00 FF DD 00 ED
00000CD0  96 FF 00 01 FF 12 02 12 19 1B 0C 1F 1E 0A FF FF  |I...............|  69 00 FF FE 00 ED FD ED E6 E4 F3 E0 E1 F5 00 00
00000CE0  12 26 FF 00 04 0C 07 0B 06 FF 12 0B FF 00 04 0C  |.Y..............|  ED D9 00 FF FB F3 F8 F4 F9 00 ED F4 00 FF FB F3
00000CF0  07 0B 06 FF 12 0C FF 00 09 0C 07 FF 12 33 FF 00  |.............L..|  F8 F4 F9 00 ED F3 00 FF F6 F3 F8 00 ED CC 00 FF
00000D00  09 0C 07 FF 12 33 FF 00 09 0C 07 FF 12 33 FF 00  |.....L.......L..|  F6 F3 F8 00 ED CC 00 FF F6 F3 F8 00 ED CC 00 FF
00000D10  09 0C 07 FF 12 33 FF 00 1F 04 11 FF 12 28 17 11  |.....L.......W..|  F6 F3 F8 00 ED CC 00 FF E0 FB EE 00 ED D7 E8 EE
00000D20  FF 00 21 FF 12 21 FF 0C 07 04 0D FF 17 0D 12 24  |..~..~.........{|  00 FF DE 00 ED DE 00 F3 F8 FB F2 00 E8 F2 ED DB
00000D30  FF 0C 07 04 0E FF 17 0E 12 25 FF 00 09 0C 07 FF  |.........Z......|  00 F3 F8 FB F1 00 E8 F1 ED DA 00 FF F6 F3 F8 00
00000D40  12 33 FF 0C 07 04 23 FF 12 5E FF 0C 07 04 22 FF  |.L....|.......}.|  ED CC 00 F3 F8 FB DC 00 ED A1 00 F3 F8 FB DD 00
00000D50  19 22 23 12 5D FF 00 01 FF 12 03 FF 00 01 FF 12  |.}|.............|  E6 DD DC ED A2 00 FF FE 00 ED FC 00 FF FE 00 ED
00000D60  83 FF 00 05 FF 12 00 FF 0B 07 08 06 FF 12 35 FF  ||.............J.|  7C 00 FF FA 00 ED FF 00 F4 F8 F7 F9 00 ED CA 00
00000D70  0C 07 08 06 FF 12 00 FF 0C 07 08 06 FF 12 00 FF  |................|  F3 F8 F7 F9 00 ED FF 00 F3 F8 F7 F9 00 ED FF 00
00000D80  09 06 FF 12 8D FF 0C 07 08 07 FF 12 89 FF 09 07  |....R.......V...|  F6 F9 00 ED 72 00 F3 F8 F7 F8 00 ED 76 00 F6 F8
00000D90  FF 12 8D FF 09 08 FF 12 8D FF 0C 07 08 08 FF 12  |..R.....R.......|  00 ED 72 00 F6 F7 00 ED 72 00 F3 F8 F7 F7 00 ED
00000DA0  8E FF 00 04 0C 07 0B 06 FF 12 0B FF 00 04 0C 07  |Q...............|  71 00 FF FB F3 F8 F4 F9 00 ED F4 00 FF FB F3 F8
00000DB0  0B 06 FF 12 0C FF 00 28 FF 12 6A FF 00 28 0C 11  |.......W.....W..|  F4 F9 00 ED F3 00 FF D7 00 ED 95 00 FF D7 F3 EE
00000DC0  FF 12 6B FF 00 05 0B 06 FF 12 0C FF 09 19 FF 12  |................|  00 ED 94 00 FF FA F4 F9 00 ED F3 00 F6 E6 00 ED
00000DD0  8D FF 0C 07 08 19 FF 12 8F FF 0C 07 06 19 FF 12  |R.......P.......|  72 00 F3 F8 F7 E6 00 ED 70 00 F3 F8 F9 E6 00 ED
00000DE0  8F FF 0C 07 08 17 0B 0D FF 12 2D 12 2F FF 0C 07  |P.........R.P...|  70 00 F3 F8 F7 E8 F4 F2 00 ED D2 ED D0 00 F3 F8
00000DF0  08 17 0D 0D FF FF 12 2E 12 2F FF 09 17 FF 12 8D  |.......Q.P.....R|  F7 E8 F2 F2 00 00 ED D1 ED D0 00 F6 E8 00 ED 72
00000E00  FF 00 08 0F 0F 14 FF 12 29 FF 00 08 0E 0F 0A FF  |........V.......|  00 FF F7 F0 F0 EB 00 ED D6 00 FF F7 F1 F0 F5 00
00000E10  12 2A FF 00 24 0B 10 FF 12 29 FF 00 24 0C 10 FF  |.U..{....V..{...|  ED D5 00 FF DB F4 EF 00 ED D6 00 FF DB F3 EF 00
00000E20  12 2A FF 00 09 0C 07 FF 12 34 FF 00 09 0C 07 FF  |.U.......K......|  ED D5 00 FF F6 F3 F8 00 ED CB 00 FF F6 F3 F8 00
00000E30  12 34 FF 00 09 0C 07 FF 12 34 FF 00 09 0C 07 FF  |.K.......K......|  ED CB 00 FF F6 F3 F8 00 ED CB 00 FF F6 F3 F8 00
00000E40  12 34 FF 00 02 0C 07 FF 12 8A FF 00 1F 04 11 FF  |.K.......U......|  ED CB 00 FF FD F3 F8 00 ED 75 00 FF E0 FB EE 00
00000E50  12 28 17 11 FF 00 0A 0C 07 FF 12 47 FF 04 0C FF  |.W..............|  ED D7 E8 EE 00 FF F5 F3 F8 00 ED B8 00 FB F3 00
00000E60  12 1E FF 00 21 FF 12 21 FF 00 22 0C 07 FF 12 22  |....~..~..}....}|  ED E1 00 FF DE 00 ED DE 00 FF DD F3 F8 00 ED DD
00000E70  FF 00 04 0C 07 FF 12 27 17 10 18 0F FF 00 09 0C  |.......X........|  00 FF FB F3 F8 00 ED D8 E8 EF E7 F0 00 FF F6 F3
00000E80  07 FF 12 32 FF 00 04 0C 07 FF 12 27 17 10 18 0F  |...M.......X....|  F8 00 ED CD 00 FF FB F3 F8 00 ED D8 E8 EF E7 F0
00000E90  FF 0C 07 04 0D FF 12 84 FF 0C 07 04 0E FF 12 84  |.......{.......{|  00 F3 F8 FB F2 00 ED 7B 00 F3 F8 FB F1 00 ED 7B
00000EA0  FF 09 1A FF 12 8D FF 0C 07 08 1A FF 12 90 FF 00  |.....R.......O..|  00 F6 E5 00 ED 72 00 F3 F8 F7 E5 00 ED 6F 00 FF
00000EB0  09 0C 07 FF 12 34 FF 00 25 0C 07 FF 12 3C FF 00  |.....K..Z....C..|  F6 F3 F8 00 ED CB 00 FF DA F3 F8 00 ED C3 00 FF
00000EC0  25 0C 10 FF 12 39 FF 00 25 0C 11 FF 12 3A FF 00  |Z....F..Z....E..|  DA F3 EF 00 ED C6 00 FF DA F3 EE 00 ED C5 00 FF
00000ED0  25 0C 12 FF 12 3B FF 00 25 0C 0F FF 12 38 FF 00  |Z....D..Z....G..|  DA F3 ED 00 ED C4 00 FF DA F3 F0 00 ED C7 00 FF
00000EE0  27 0B 12 FF 12 6F 12 75 FF 00 27 0C 12 FF 12 6F  |X.........X.....|  D8 F4 ED 00 ED 90 ED 8A 00 FF D8 F3 ED 00 ED 90
00000EF0  12 70 FF 00 27 0D 12 0B FF 12 71 FF 00 27 0D 12  |....X........X..|  ED 8F 00 FF D8 F2 ED F4 00 ED 8E 00 FF D8 F2 ED
00000F00  0C FF 12 72 FF 00 27 0D 12 0D FF 12 73 FF 00 27  |......X........X|  F3 00 ED 8D 00 FF D8 F2 ED F2 00 ED 8C 00 FF D8
00000F10  0D 12 0E FF 12 74 FF 00 24 0C 07 0F 10 1E FF 12  |........{.......|  F2 ED F1 00 ED 8B 00 FF DB F3 F8 F0 EF E1 00 ED
00000F20  00 FF 00 24 0C 07 0D 10 1E FF 12 9B FF 0C 07 08  |...{.......D....|  FF 00 FF DB F3 F8 F2 EF E1 00 ED 64 00 F3 F8 F7
00000F30  1C FF 12 45 FF 09 1C FF 12 8D FF 00 0A 0C 07 FF  |.........R......|  E3 00 ED BA 00 F6 E3 00 ED 72 00 FF F5 F3 F8 00
00000F40  12 41 FF 0C 07 08 1F FF 12 49 FF 09 1F FF 12 8D  |...............R|  ED BE 00 F3 F8 F7 E0 00 ED B6 00 F6 E0 00 ED 72
00000F50  FF 00 1C 0B 12 FF 12 55 FF 00 1C 0D 12 0B FF 12  |................|  00 FF E3 F4 ED 00 ED AA 00 FF E3 F2 ED F4 00 ED
00000F60  51 12 4F FF 00 1C 0D 12 0C FF 12 52 12 4F FF 00  |................|  AE ED B0 00 FF E3 F2 ED F3 00 ED AD ED B0 00 FF
00000F70  1C 0D 12 0D FF 12 53 12 4F FF 00 1C 0D 12 0E FF  |................|  E3 F2 ED F2 00 ED AC ED B0 00 FF E3 F2 ED F1 00
00000F80  12 54 12 4F FF 00 24 05 24 FF 12 55 FF 00 24 04  |......{.{.....{.|  ED AB ED B0 00 FF DB FA DB 00 ED AA 00 FF DB FB
00000F90  24 0F 10 14 FF 12 62 FF 00 24 04 24 0D 10 14 FF  |{........{.{....|  DB F0 EF EB 00 ED 9D 00 FF DB FB DB F2 EF EB 00
00000FA0  12 63 FF 00 1E 0C 07 04 22 FF 12 5A FF 0C 07 0F  |........}.......|  ED 9C 00 FF E1 F3 F8 FB DD 00 ED A5 00 F3 F8 F0
00000FB0  16 14 04 23 FF 12 5B FF 0C 07 0D 16 14 04 23 FF  |...|..........|.|  E9 EB FB DC 00 ED A4 00 F3 F8 F2 E9 EB FB DC 00
00000FC0  12 64 FF 0C 07 0D 16 14 04 24 FF 12 64 FF 0C 07  |.........{......|  ED 9B 00 F3 F8 F2 E9 EB FB DB 00 ED 9B 00 F3 F8
00000FD0  0F 16 14 04 24 FF 12 5B FF 0C 07 0D 16 14 04 25  |....{..........Z|  F0 E9 EB FB DB 00 ED A4 00 F3 F8 F2 E9 EB FB DA
00000FE0  FF 12 64 FF 0C 07 0F 16 14 04 25 FF 12 5B FF 00  |..........Z.....|  00 ED 9B 00 F3 F8 F0 E9 EB FB DA 00 ED A4 00 FF
00000FF0  04 0C 07 FF 12 80 FF 00 1B FF 12 82 FF 04 28 FF  |...........}..W.|  FB F3 F8 00 ED 7F 00 FF E4 00 ED 7D 00 FB D7 00
00001000  12 94 FF 00 1B FF 12 00 FF 00 1B FF 12 00 FF 00  |.K..............|  ED 6B 00 FF E4 00 ED FF 00 FF E4 00 ED FF 00 FF
00001010  1B FF 12 00 FF 00 1B FF 12 00 FF 00 1C 0D 12 0B  |................|  E4 00 ED FF 00 FF E4 00 ED FF 00 FF E3 F2 ED F4
00001020  FF 12 56 FF 00 1C 0D 12 0C FF 12 57 FF 00 1C 0D  |................|  00 ED A9 00 FF E3 F2 ED F3 00 ED A8 00 FF E3 F2
00001030  12 0D FF 12 58 FF 00 1C 0D 12 0E FF 12 59 FF 00  |................|  ED F2 00 ED A7 00 FF E3 F2 ED F1 00 ED A6 00 FF
00001040  1C 0B 12 FF 12 00 FF 0D 0B FF FF 12 14 04 FF 04  |................|  E3 F4 ED 00 ED FF 00 F2 F4 00 00 ED EB FB 00 FB
00001050  00 FF 12 0E FF 08 04 FF 12 0F 19 04 00 FF 00 25  |...............Z|  FF 00 ED F1 00 F7 FB 00 ED F0 E6 FB FF 00 FF DA
00001060  0C 07 0B 10 FF 1F 10 0A 12 2B 12 37 04 FF 00 25  |.........T.H...Z|  F3 F8 F4 EF 00 E0 EF F5 ED D4 ED C8 FB 00 FF DA
00001070  0C 07 0C 10 FF 12 0E FF 00 25 0C 07 0B 11 FF 1F  |.........Z......|  F3 F8 F3 EF 00 ED F1 00 FF DA F3 F8 F4 EE 00 E0
00001080  11 0A 12 2B 12 37 04 FF 00 25 0C 07 0C 11 FF 12  |...T.H...Z......|  EE F5 ED D4 ED C8 FB 00 FF DA F3 F8 F3 EE 00 ED
00001090  0E FF 00 25 0C 07 0B 0F FF 1F 0F 0A 12 2B 12 37  |...Z.........T.H|  F1 00 FF DA F3 F8 F4 F0 00 E0 F0 F5 ED D4 ED C8
000010A0  04 FF 00 25 0C 07 0C 0F FF 12 0E FF 00 25 0C 07  |...Z.........Z..|  FB 00 FF DA F3 F8 F3 F0 00 ED F1 00 FF DA F3 F8
000010B0  0B 12 FF 1F 12 0D 12 2B 12 37 04 FF 00 25 0C 07  |.......T.H...Z..|  F4 ED 00 E0 ED F2 ED D4 ED C8 FB 00 FF DA F3 F8
000010C0  0C 12 FF 12 0E FF 04 04 FF 12 10 FF 08 00 FF 12  |................|  F3 ED 00 ED F1 00 FB FB 00 ED EF 00 F7 FF 00 ED
000010D0  11 19 04 00 FF 00 25 0C 07 0D 10 0A FF 1C 10 12  |......Z.........|  EE E6 FB FF 00 FF DA F3 F8 F2 EF F5 00 E3 EF ED
000010E0  2B 12 36 04 FF 00 25 0C 07 0B 10 FF 12 10 FF 00  |T.I...Z.........|  D4 ED C9 FB 00 FF DA F3 F8 F4 EF 00 ED EF 00 FF
000010F0  25 0C 07 0E 10 0A FF 12 31 FF 00 25 0C 07 0B 19  |Z.......N..Z....|  DA F3 F8 F1 EF F5 00 ED CE 00 FF DA F3 F8 F4 E6
00001100  0C 11 FF 1C 11 12 2B 12 36 04 FF 00 25 0C 07 0B  |......T.I...Z...|  F3 EE 00 E3 EE ED D4 ED C9 FB 00 FF DA F3 F8 F4
00001110  11 FF 12 10 FF 00 25 0C 07 0C 19 FF 12 31 FF 00  |......Z......N..|  EE 00 ED EF 00 FF DA F3 F8 F3 E6 00 ED CE 00 FF
00001120  25 0C 07 0C 0F FF 1C 0F 12 2B 12 36 04 FF 00 25  |Z........T.I...Z|  DA F3 F8 F3 F0 00 E3 F0 ED D4 ED C9 FB 00 FF DA
00001130  0C 07 0B 0F FF 12 10 FF 00 25 0C 07 0C 12 FF 1C  |.........Z......|  F3 F8 F4 F0 00 ED EF 00 FF DA F3 F8 F3 ED 00 E3
00001140  12 12 2B 12 36 04 FF 00 25 0C 07 0B 12 FF 12 10  |..T.I...Z.......|  ED ED D4 ED C9 FB 00 FF DA F3 F8 F4 ED 00 ED EF
00001150  FF 00 02 0C 07 08 06 FF 12 17 FF 00 08 08 06 FF  |................|  00 FF FD F3 F8 F7 F9 00 ED E8 00 FF F7 F7 F9 00
00001160  19 06 1B 15 1B 05 FF 00 02 0C 07 FF 15 07 19 07  |................|  E6 F9 E4 EA E4 FA 00 FF FD F3 F8 00 EA F8 E6 F8
00001170  0A 17 0B 12 09 1F 05 03 1C 09 1D 1E 05 FF 00 02  |................|  F5 E8 F4 ED F6 E0 FA FC E3 F6 E2 E1 FA 00 FF FD
00001180  0C 07 08 08 FF 12 18 FF 00 28 08 1F 0B 11 FF 17  |.........W......|  F3 F8 F7 F7 00 ED E7 00 FF D7 F7 E0 F4 EE 00 E8
00001190  1F 18 26 12 31 FF 00 28 08 1F 0C 11 FF 17 1F 17  |..Y.N..W........|  E0 E7 D9 ED CE 00 FF D7 F7 E0 F3 EE 00 E8 E0 E8
000011A0  20 1D 1E 14 12 6C FF FF 09 0A FF 00 08 0E 0D 01  |................|  DF E2 E1 EB ED 93 00 00 F6 F5 00 FF F7 F1 F2 FE
000011B0  0D 0F 14 04 1B FF 12 2C FF 00 08 0D 0D 01 0D 0F  |.......S........|  F2 F0 EB FB E4 00 ED D3 00 FF F7 F2 F2 FE F2 F0
000011C0  14 04 1B FF 12 2C 1B 0D 1D 1E 14 FF 00 08 0F 0F  |.....S..........|  EB FB E4 00 ED D3 E4 F2 E2 E1 EB 00 FF F7 F0 F0
000011D0  14 FF 12 31 FF 00 08 0D 0F 14 0B 0D 04 1B FF 12  |...N............|  EB 00 ED CE 00 FF F7 F2 F0 EB F4 F2 FB E4 00 ED
000011E0  2C FF 00 05 0B 06 FF 12 0D 17 15 18 14 1F 06 03  |S...............|  D3 00 FF FA F4 F9 00 ED F2 E8 EA E7 EB E0 F9 FC
000011F0  FF 00 05 0B 0C FF 1B 0C 1D 1E 0A FF 00 21 FF 12  |.............~..|  00 FF FA F4 F3 00 E4 F3 E2 E1 F5 00 FF DE 00 ED
00001200  99 FF 00 22 FF 12 96 FF 04 0C FF 12 1E FF 00 09  |F..}..I.........|  66 00 FF DD 00 ED 69 00 FB F3 00 ED E1 00 FF F6
00001210  0C 07 FF 12 32 FF 0C 07 08 1C FF 12 46 FF 00 02  |....M...........|  F3 F8 00 ED CD 00 F3 F8 F7 E3 00 ED B9 00 FF FD
00001220  0C 07 08 06 FF 12 17 FF 00 08 08 06 FF 19 06 1B  |................|  F3 F8 F7 F9 00 ED E8 00 FF F7 F7 F9 00 E6 F9 E4
00001230  15 1B 05 FF 00 02 0C 07 FF 15 07 19 07 0A 17 0B  |................|  EA E4 FA 00 FF FD F3 F8 00 EA F8 E6 F8 F5 E8 F4
00001240  12 09 1F 05 03 1C 09 1D 1E 05 FF 00 1A 04 1E 08  |................|  ED F6 E0 FA FC E3 F6 E2 E1 FA 00 FF E5 FB E1 F7
00001250  08 FF 12 4D 09 0A 03 FF 00 1A 04 21 08 08 FF 12  |...........~....|  F7 00 ED B2 F6 F5 FC 00 FF E5 FB DE F7 F7 00 ED
00001260  4D 09 0A 03 FF 00 02 0C 07 08 08 FF 12 18 FF 00  |................|  B2 F6 F5 FC 00 FF FD F3 F8 F7 F7 00 ED E7 00 FF
00001270  05 0C 0D FF 15 17 19 17 18 12 30 FF 00 05 0B 0D  |..........O.....|  FA F3 F2 00 EA E8 E6 E8 E7 ED CF 00 FF FA F4 F2
00001280  FF 15 17 19 17 18 12 30 1F 0D 01 FF 00 1A 08 1C  |.......O........|  00 EA E8 E6 E8 E7 ED CF E0 F2 FE 00 FF E5 F7 E3
00001290  04 1E FF 12 4D 09 0A 03 FF 00 1A 04 21 08 1F FF  |............~...|  FB E1 00 ED B2 F6 F5 FC 00 FF E5 FB DE F7 E0 00
000012A0  12 4D 09 0A 03 FF 00 28 08 1F 0B 11 FF 17 1F 18  |.......W........|  ED B2 F6 F5 FC 00 FF D7 F7 E0 F4 EE 00 E8 E0 E7
000012B0  26 12 30 FF 00 28 08 1F 0C 11 FF 17 1F 17 20 1D  |Y.O..W..........|  D9 ED CF 00 FF D7 F7 E0 F3 EE 00 E8 E0 E8 DF E2
000012C0  1E 14 12 6C FF 00 24 0C 07 08 23 FF 15 23 17 23  |......{...|..|.||  E1 EB ED 93 00 FF DB F3 F8 F7 DC 00 EA DC E8 DC
000012D0  18 24 12 60 FF 00 1D 0C 07 08 23 0C 16 FF 15 23  |.{........|....||  E7 DB ED 9F 00 FF E2 F3 F8 F7 DC F3 E9 00 EA DC
000012E0  17 23 18 25 12 61 FF 00 1D 0C 07 08 23 0B 16 FF  |.|.Z........|...|  E8 DC E7 DA ED 9E 00 FF E2 F3 F8 F7 DC F4 E9 00
000012F0  15 23 17 23 18 25 1F 16 0A 12 61 FF 00 27 04 23  |.|.|.Z.......X.||  EA DC E8 DC E7 DA E0 E9 F5 ED 9E 00 FF D8 FB DC
00001300  FF 17 23 18 27 1F 19 14 1D 1E 0A 12 6E FF 00 01  |..|.X...........|  00 E8 DC E7 D8 E0 E6 EB E2 E1 F5 ED 91 00 FF FE
00001310  FF 12 02 12 19 1B 0C 1F 1E 0A FF 00 0A 0C 07 0E  |................|  00 ED FD ED E6 E4 F3 E0 E1 F5 00 FF F5 F3 F8 F1
00001320  13 09 FF 12 43 FF 00 0A 0C 07 0B 13 FF 1F 13 0A  |................|  EC F6 00 ED BC 00 FF F5 F3 F8 F4 EC 00 E0 EC F5
00001330  12 3F 18 1C FF 00 21 FF 12 99 FF 00 22 FF 12 96  |.`....~..F..}..I|  ED C0 E7 E3 00 FF DE 00 ED 66 00 FF DD 00 ED 69
00001340  FF 00 0A 0C 07 0E 13 09 FF 12 44 FF 00 0A 0C 07  |................|  00 FF F5 F3 F8 F1 EC F6 00 ED BB 00 FF F5 F3 F8
00001350  0B 13 FF 12 40 FF FF 12 48 FF 04 1E FF 12 4B 1F  |................|  F4 EC 00 ED BF 00 00 ED B7 00 FB E1 00 ED B4 E0
00001360  06 02 FF 08 08 0C 06 FF 12 4E 09 0A 03 FF 08 1C  |................|  F9 FD 00 F7 F7 F3 F9 00 ED B1 F6 F5 FC 00 F7 E3
00001370  0C 06 FF 1C 06 19 1E 1F 19 1C 21 15 21 14 1F 1D  |..........~.~...|  F3 F9 00 E3 F9 E6 E1 E0 E6 E3 DE EA DE EB E0 E2
00001380  1E 1E 12 4C FF 00 1C 0C 12 FF 1F 12 0B 12 51 12  |................|  E1 E1 ED B3 00 FF E3 F3 ED 00 E0 ED F4 ED AE ED
00001390  4F FF 00 1C 0C 12 FF 1F 12 0C 12 52 12 4F FF 00  |................|  B0 00 FF E3 F3 ED 00 E0 ED F3 ED AD ED B0 00 FF
000013A0  1C 0C 12 FF 1F 12 0D 12 53 12 4F FF 00 1C 0C 12  |................|  E3 F3 ED 00 E0 ED F2 ED AC ED B0 00 FF E3 F3 ED
000013B0  FF 1F 12 0E 12 54 12 4F FF 00 1C 0B 12 FF 12 31  |...............N|  00 E0 ED F1 ED AB ED B0 00 FF E3 F4 ED 00 ED CE
000013C0  FF 0C 07 04 22 FF 12 5F 09 0A 03 FF 0C 07 04 23  |....}..........||  00 F3 F8 FB DD 00 ED A0 F6 F5 FC 00 F3 F8 FB DC
000013D0  FF 12 5F 09 0A 03 FF 04 23 FF 12 64 FF 04 24 FF  |........|.....{.|  00 ED A0 F6 F5 FC 00 FB DC 00 ED 9B 00 FB DB 00
000013E0  12 65 FF 04 25 FF 12 65 FF 04 22 FF 12 95 FF FF  |....Z.....}..J..|  ED 9A 00 FB DA 00 ED 9A 00 FB DD 00 ED 6A 00 00
000013F0  12 66 FF 01 01 01 05 FF 12 31 04 FF FF 12 6D FF  |.........N......|  ED 99 00 FE FE FE FA 00 ED CE FB 00 00 ED 92 00
00001400  00 02 0C 07 FF 12 87 FF 00 28 04 20 FF 12 76 FF  |......X..W......|  FF FD F3 F8 00 ED 78 00 FF D7 FB DF 00 ED 89 00
00001410  00 28 05 20 FF 11 27 01 FF 00 27 FF 11 28 01 FF  |.W....X...X..W..|  FF D7 FA DF 00 EE D8 FE 00 FF D8 00 EE D7 FE 00
00001420  00 27 0C 18 0C 19 FF 1B 1A 12 77 FF 00 27 0B 18  |.X...........X..|  FF D8 F3 E7 F3 E6 00 E4 E5 ED 88 00 FF D8 F4 E7
00001430  FF 12 78 04 FF 00 27 0B 19 FF 12 78 04 FF 08 06  |......X.........|  00 ED 87 FB 00 FF D8 F4 E6 00 ED 87 FB 00 F7 F9
00001440  FF 12 8B FF 08 07 FF 12 8B FF 08 06 FF 12 8C FF  |..T.....T.....S.|  00 ED 74 00 F7 F8 00 ED 74 00 F7 F9 00 ED 73 00
00001450  08 07 FF 12 8B FF 08 28 FF 17 28 12 93 FF FF 12  |....T..W..W.L...|  F7 F8 00 ED 74 00 F7 D7 00 E8 D7 ED 6C 00 00 ED
00001460  9C 02 09 0A 03 FF FF 12 9E FF FF 12 9D FF 00 0A  |C.......A...B...|  63 FD F6 F5 FC 00 00 ED 61 00 00 ED 62 00 FF F5
00001470  FF 12 9F FF 01 FF 1F 08 01 FF 2C 08 01 FF 39 08  |..`.......S...F.|  00 ED 60 00 FE 00 E0 F7 FE 00 D3 F7 FE 00 C6 F7
00001480  01 FF 42 08 01 FF 4F 08 01 FF 5A 08 01 FF 63 08  |................|  FE 00 BD F7 FE 00 B0 F7 FE 00 A5 F7 FE 00 9C F7
00001490  02 FF 6C 08 02 FF 75 08 02 FF 80 08 03 FF 89 08  |..............V.|  FD 00 93 F7 FD 00 8A F7 FD 00 7F F7 FC 00 76 F7
000014A0  03 FF 93 08 04 FF A2 08 04 FF AA 08 04 FF B9 08  |..L...]...u...f.|  FC 00 6C F7 FB 00 5D F7 FB 00 55 F7 FB 00 46 F7
000014B0  07 FF C2 08 08 FF CB 08 09 FF D4 08 09 FF DC 08  |..=...4...+...#.|  F8 00 3D F7 F7 00 34 F7 F6 00 2B F7 F6 00 23 F7
000014C0  0A FF E4 08 0A FF EC 08 0A FF FE 08 0A FF 0B 09  |................|  F5 00 1B F7 F5 00 13 F7 F5 00 01 F7 F5 00 F4 F6
000014D0  0A FF 18 09 0A FF 21 09 0A FF 30 09 17 70 39 09  |......~...O...F.|  F5 00 E7 F6 F5 00 DE F6 F5 00 CF F6 E8 8F C6 F6
000014E0  17 70 41 09 17 70 47 09 17 71 50 09 17 71 56 09  |................|  E8 8F BE F6 E8 8F B8 F6 E8 8E AF F6 E8 8E A9 F6
000014F0  23 70 5F 09 23 70 6F 09 23 71 79 09 23 71 89 09  ||...|...|...|.V.|  DC 8F A0 F6 DC 8F 90 F6 DC 8E 86 F6 DC 8E 76 F6
00001500  23 71 93 09 24 70 9E 09 24 70 AE 09 24 71 B8 09  ||.L.{.A.{.q.{.g.|  DC 8E 6C F6 DB 8F 61 F6 DB 8F 51 F6 DB 8E 47 F6
00001510  24 71 C9 09 24 71 D3 09 25 70 DD 09 25 70 ED 09  |{.6.{.,.Z.".Z...|  DB 8E 36 F6 DB 8E 2C F6 DA 8F 22 F6 DA 8F 12 F6
00001520  25 71 F7 09 25 71 06 0A 26 70 10 0A 26 70 20 0A  |Z...Z...Y...Y...|  DA 8E 08 F6 DA 8E F9 F5 D9 8F EF F5 D9 8F DF F5
00001530  26 71 2A 0A 26 71 39 0A 64 16 43 0A 64 18 50 0A  |Y.U.Y.F.........|  D9 8E D5 F5 D9 8E C6 F5 9B E9 BC F5 9B E7 AF F5
00001540  64 19 59 0A 64 19 62 0A 64 19 6E 0A 64 1A 77 0A  |................|  9B E6 A6 F5 9B E6 9D F5 9B E6 91 F5 9B E5 88 F5
00001550  64 1A 85 0A 64 1A 8E 0A 64 1B 95 0A 64 1C 9C 0A  |..Z...Q...J...C.|  9B E5 7A F5 9B E5 71 F5 9B E4 6A F5 9B E3 63 F5
00001560  64 1C A8 0A 64 1E B4 0A 64 1F BB 0A 64 1F C4 0A  |..w...k...d...;.|  9B E3 57 F5 9B E1 4B F5 9B E0 44 F5 9B E0 3B F5
00001570  64 1F D0 0A 64 29 DC 0A 64 2A E4 0A 64 30 EC 0A  |../..V#..U...O..|  9B E0 2F F5 9B D6 23 F5 9B D5 1B F5 9B CF 13 F5
00001580  64 30 F6 0A 64 31 00 0B 64 34 07 0B 64 34 16 0B  |.O...N...K...K..|  9B CF 09 F5 9B CE FF F4 9B CB F8 F4 9B CB E9 F4
00001590  64 35 20 0B 64 36 28 0B 64 36 35 0B 64 36 3C 0B  |.J...IW..IJ..IC.|  9B CA DF F4 9B C9 D7 F4 9B C9 CA F4 9B C9 C3 F4
000015A0  64 37 4B 0B 64 3E 52 0B 64 3E 5F 0B 64 3E 69 0B  |.H...A...A...A..|  9B C8 B4 F4 9B C1 AD F4 9B C1 A0 F4 9B C1 96 F4
000015B0  64 3E 78 0B 64 42 87 0B 64 68 8E 0B 64 FF 91 0B  |.A....X...Q...N.|  9B C1 87 F4 9B BD 78 F4 9B 97 71 F4 9B 00 6E F4
000015C0  65 19 99 0B 65 1A 9E 0B 65 1B A3 0B 65 1E A8 0B  |..F...A...\...w.|  9A E6 66 F4 9A E5 61 F4 9A E4 5C F4 9A E1 57 F4
000015D0  65 1F AD 0B 65 1F B4 0B 65 31 BA 0B 65 36 BF 0B  |..r...k..Ne..I@.|  9A E0 52 F4 9A E0 4B F4 9A CE 45 F4 9A C9 40 F4
000015E0  65 37 C4 0B 65 3E C9 0B 65 3E D0 0B 65 42 D7 0B  |.H;..A6..A/...(.|  9A C8 3B F4 9A C1 36 F4 9A C1 2F F4 9A BD 28 F4
000015F0  66 1E DC 0B 66 1F E1 0B 66 1F EA 0B 66 1F F0 0B  |..#.............|  99 E1 23 F4 99 E0 1E F4 99 E0 15 F4 99 E0 0F F4
00001600  66 31 F6 0B 67 1E FB 0B 67 1F 02 0C 67 1F 0B 0C  |.N..............|  99 CE 09 F4 98 E1 04 F4 98 E0 FD F3 98 E0 F4 F3
00001610  67 1F 13 0C 67 31 1B 0C 68 FF 22 0C 69 FF 25 0C  |.....N....}...Z.|  98 E0 EC F3 98 CE E4 F3 97 00 DD F3 96 00 DA F3
00001620  6A FF 28 0C 6B FF 2E 0C 6C FF 32 0C 6D 16 36 0C  |..W...Q...M...I.|  95 00 D7 F3 94 00 D1 F3 93 00 CD F3 92 E9 C9 F3
00001630  6D 1C 43 0C 6D 20 54 0C 6D 20 63 0C 6D 20 72 0C  |................|  92 E3 BC F3 92 DF AB F3 92 DF 9C F3 92 DF 8D F3
00001640  6D 20 7C 0C 6D 20 86 0C 6D 20 91 0C 6D 20 9F 0C  |......Y...N...`.|  92 DF 83 F3 92 DF 79 F3 92 DF 6E F3 92 DF 60 F3
00001650  6D 20 AF 0C 6D 2B C6 0C 6D 2C CC 0C 6E 16 D2 0C  |..p..T9..S3...-.|  92 DF 50 F3 92 D4 39 F3 92 D3 33 F3 91 E9 2D F3
00001660  6E 18 DF 0C 6E 1C E3 0C 6E 1D ED 0C 6E 23 F7 0C  |.. ..........|..|  91 E7 20 F3 91 E3 1C F3 91 E2 12 F3 91 DC 08 F3
00001670  6E 24 FF 0C 6E 25 07 0D 6E 26 0F 0D 6E 28 17 0D  |.{...Z...Y...W..|  91 DB 00 F3 91 DA F8 F2 91 D9 F0 F2 91 D7 E8 F2
00001680  6E 2B 21 0D 6E 30 27 0D 6E 30 31 0D 6E 32 3B 0D  |.T~..OX..ON..MD.|  91 D4 DE F2 91 CF D8 F2 91 CF CE F2 91 CD C4 F2
00001690  6E 3E 43 0D 6E 3E 4B 0D 6F 14 56 0D 6F 15 5C 0D  |.A...A..........|  91 C1 BC F2 91 C1 B4 F2 90 EB A9 F2 90 EA A3 F2
000016A0  6F 15 62 0D 6F 19 68 0D 6F 19 70 0D 6F 19 78 0D  |................|  90 EA 9D F2 90 E6 97 F2 90 E6 8F F2 90 E6 87 F2
000016B0  6F 19 80 0D 6F 1A 86 0D 6F 1A 8E 0D 6F 1B 94 0D  |......Y...Q...K.|  90 E6 7F F2 90 E5 79 F2 90 E5 71 F2 90 E4 6B F2
000016C0  6F 1B 9A 0D 6F 1C A2 0D 6F 1D AC 0D 6F 1D B6 0D  |..E...]...s...i.|  90 E4 65 F2 90 E3 5D F2 90 E2 53 F2 90 E2 49 F2
000016D0  6F 1D BC 0D 6F 1D C4 0D 6F 1E CC 0D 6F 1E D2 0D  |..c...;...3...-.|  90 E2 43 F2 90 E2 3B F2 90 E1 33 F2 90 E1 2D F2
000016E0  6F 1E DA 0D 6F 1F E2 0D 6F 1F EE 0D 6F 1F FB 0D  |..%.............|  90 E1 25 F2 90 E0 1D F2 90 E0 11 F2 90 E0 04 F2
000016F0  6F 22 01 0E 6F 22 0A 0E 6F 22 13 0E 6F 22 1B 0E  |.}...}...}...}..|  90 DD FE F1 90 DD F5 F1 90 DD EC F1 90 DD E4 F1
00001700  6F 23 23 0E 6F 24 2B 0E 6F 25 33 0E 6F 26 3B 0E  |.||..{T..ZL..YD.|  90 DC DC F1 90 DB D4 F1 90 DA CC F1 90 D9 C4 F1
00001710  6F 27 43 0E 6F 28 4B 0E 6F 29 55 0E 6F 2A 5D 0E  |.X...W...V...U..|  90 D8 BC F1 90 D7 B4 F1 90 D6 AA F1 90 D5 A2 F1
00001720  6F 2B 63 0E 6F 2C 69 0E 6F 2C 71 0E 6F 2D 7D 0E  |.T...S...S...R..|  90 D4 9C F1 90 D3 96 F1 90 D3 8E F1 90 D2 82 F1
00001730  6F 2F 85 0E 6F 30 91 0E 6F 30 99 0E 6F 31 A1 0E  |.PZ..ON..OF..N^.|  90 D0 7A F1 90 CF 6E F1 90 CF 66 F1 90 CE 5E F1
00001740  6F 31 A7 0E 6F 32 AF 0E 6F 33 B7 0E 6F 33 BF 0E  |.Nx..Mp..Lh..L@.|  90 CE 58 F1 90 CD 50 F1 90 CC 48 F1 90 CC 40 F1
00001750  6F 33 C7 0E 6F 33 CF 0E 6F 33 D7 0E 6F 33 DF 0E  |.L8..L0..L(..L .|  90 CC 38 F1 90 CC 30 F1 90 CC 28 F1 90 CC 20 F1
00001760  6F 33 E9 0E 6F 33 F3 0E 6F 33 FC 0E 6F 33 05 0F  |.L...L...L...L..|  90 CC 16 F1 90 CC 0C F1 90 CC 03 F1 90 CC FA F0
00001770  6F 33 0E 0F 6F 33 17 0F 6F 33 22 0F 6F 34 2D 0F  |.L...L...L}..KR.|  90 CC F1 F0 90 CC E8 F0 90 CC DD F0 90 CB D2 F0
00001780  6F 34 35 0F 6F 35 3B 0F 6F 36 43 0F 6F 36 4B 0F  |.KJ..JD..I...I..|  90 CB CA F0 90 CA C4 F0 90 C9 BC F0 90 C9 B4 F0
00001790  6F 3C 51 0F 6F 3C 59 0F 6F 3C 64 0F 6F 3C 6F 0F  |.C...C...C...C..|  90 C3 AE F0 90 C3 A6 F0 90 C3 9B F0 90 C3 90 F0
000017A0  6F 3C 7A 0F 6F 3C 85 0F 6F 3C 8D 0F 6F 3C 98 0F  |.C...CZ..CR..CG.|  90 C3 85 F0 90 C3 7A F0 90 C3 72 F0 90 C3 67 F0
000017B0  6F 3E A3 0F 6F 3E AD 0F 6F 3E B8 0F 6F 3E C3 0F  |.A\..Ar..Ag..A<.|  90 C1 5C F0 90 C1 52 F0 90 C1 47 F0 90 C1 3C F0
000017C0  6F 3E CE 0F 6F 3E D9 0F 6F 3E E4 0F 6F 40 EF 0F  |.A1..A&..A......|  90 C1 31 F0 90 C1 26 F0 90 C1 1B F0 90 BF 10 F0
000017D0  6F 41 F7 0F 6F 42 FD 0F 6F 43 03 10 6F 44 09 10  |................|  90 BE 08 F0 90 BD 02 F0 90 BC FC EF 90 BB F6 EF
000017E0  6F 45 0F 10 6F 46 15 10 6F 81 1B 10 6F 81 24 10  |.........~...~{.|  90 BA F0 EF 90 B9 EA EF 90 7E E4 EF 90 7E DB EF
000017F0  6F 81 2D 10 6F 81 36 10 6F 81 3F 10 70 17 47 10  |.~R..~I..~`.....|  90 7E D2 EF 90 7E C9 EF 90 7E C0 EF 8F E8 B8 EF
00001800  70 17 4F 10 70 17 55 10 70 23 5E 10 70 23 6E 10  |.........|...|..|  8F E8 B0 EF 8F E8 AA EF 8F DC A1 EF 8F DC 91 EF
00001810  70 24 78 10 70 24 88 10 70 25 92 10 70 25 A2 10  |.{...{W..ZM..Z].|  8F DB 87 EF 8F DB 77 EF 8F DA 6D EF 8F DA 5D EF
00001820  70 26 AC 10 70 26 BC 10 71 17 C6 10 71 17 CC 10  |.Ys..Yc...9...3.|  8F D9 53 EF 8F D9 43 EF 8E E8 39 EF 8E E8 33 EF
00001830  71 23 D5 10 71 23 E5 10 71 23 EF 10 71 24 FA 10  |.|*..|...|...{..|  8E DC 2A EF 8E DC 1A EF 8E DC 10 EF 8E DB 05 EF
00001840  71 24 0B 11 71 24 15 11 71 25 1F 11 71 25 2E 11  |.{...{...Z...ZQ.|  8E DB F4 EE 8E DB EA EE 8E DA E0 EE 8E DA D1 EE
00001850  71 26 38 11 71 26 47 11 72 19 51 11 72 19 5B 11  |.YG..Y..........|  8E D9 C7 EE 8E D9 B8 EE 8D E6 AE EE 8D E6 A4 EE
00001860  72 1A 67 11 72 1B 7E 11 72 36 88 11 72 36 96 11  |.........IW..II.|  8D E5 98 EE 8D E4 81 EE 8D C9 77 EE 8D C9 69 EE
00001870  73 FF A7 11 74 19 AB 11 74 19 B9 11 74 19 CC 11  |..x...t...f...3.|  8C 00 58 EE 8B E6 54 EE 8B E6 46 EE 8B E6 33 EE
00001880  74 19 D5 11 74 1C E2 11 74 1C F1 11 74 2B FC 11  |..*..........T..|  8B E6 2A EE 8B E3 1D EE 8B E3 0E EE 8B D4 03 EE
00001890  74 2C 02 12 77 2A 08 12 77 2D 0E 12 77 34 16 12  |.S...U...R...K..|  8B D3 FD ED 88 D5 F7 ED 88 D2 F1 ED 88 CB E9 ED
000018A0  7A 19 1E 12 7A 19 28 12 7A 1A 34 12 7A 1B 4B 12  |......W...K.....|  85 E6 E1 ED 85 E6 D7 ED 85 E5 CB ED 85 E4 B4 ED
000018B0  7A 1B 58 12 7A 1B 65 12 7A 1F 6F 12 7A 1F 7C 12  |................|  85 E4 A7 ED 85 E4 9A ED 85 E0 90 ED 85 E0 83 ED
000018C0  7A 34 8C 12 7A 36 99 12 7A 36 A6 12 7A 36 B4 12  |.KS..IF..Iy..Ik.|  85 CB 73 ED 85 C9 66 ED 85 C9 59 ED 85 C9 4B ED
000018D0  7A 3E C5 12 7A 3E D5 12 7A 3E E7 12 7A 3E FC 12  |.A:..A*..A...A..|  85 C1 3A ED 85 C1 2A ED 85 C1 18 ED 85 C1 03 ED
000018E0  7C 16 0E 13 7C 29 1B 13 7C 29 26 13 7C 2B 35 13  |.....V...VY..TJ.|  83 E9 F1 EC 83 D6 E4 EC 83 D6 D9 EC 83 D4 CA EC
000018F0  7C 2C 3B 13 7D 29 41 13 7D 29 4C 13 7E FF 56 13  |.SD..V...V......|  83 D3 C4 EC 82 D6 BE EC 82 D6 B3 EC 81 00 A9 EC
00001900  7F 36 5A 13 80 1B 63 13 80 34 6E 13 81 38 85 13  |.I.......K..~GZ.|  80 C9 A5 EC 7F E4 9C EC 7F CB 91 EC 7E C7 7A EC
00001910  81 39 92 13 81 3A 9F 13 81 3B AC 13 81 FF B9 13  |~FM.~E`.~Ds.~.f.|  7E C6 6D EC 7E C5 60 EC 7E C4 53 EC 7E 00 46 EC
00001920  82 3E C1 13 82 3E CC 13 83 3E D7 13 83 3E DD 13  |}A>.}A3.|A(.|A".|  7D C1 3E EC 7D C1 33 EC 7C C1 28 EC 7C C1 22 EC
00001930  83 3E E3 13 83 3E E9 13 83 FF EF 13 84 FF F3 13  ||A..|A..|...{...|  7C C1 1C EC 7C C1 16 EC 7C 00 10 EC 7B 00 0C EC
00001940  84 FF FC 13 85 27 00 14 85 2E 08 14 85 2E 10 14  |{...ZX..ZQ..ZQ..|  7B 00 03 EC 7A D8 FF EB 7A D1 F7 EB 7A D1 EF EB
00001950  86 FF 19 14 87 FF 20 14 87 FF 2C 14 87 FF 35 14  |Y...X...X.S.X.J.|  79 00 E6 EB 78 00 DF EB 78 00 D3 EB 78 00 CA EB
00001960  88 19 3E 14 88 1A 44 14 89 19 4A 14 89 1A 50 14  |W.A.W...V...V...|  77 E6 C1 EB 77 E5 BB EB 76 E6 B5 EB 76 E5 AF EB
00001970  8A 42 56 14 8B FF 5E 14 8C FF 66 14 8D FF 6A 14  |U...T...S...R...|  75 BD A9 EB 74 00 A1 EB 73 00 99 EB 72 00 95 EB
00001980  8E 29 6E 14 00 FF 1B 07 FF 05 00 0C 00 FF 1C 07  |QV..............|  71 D6 91 EB FF 00 E4 F8 00 FA FF F3 FF 00 E3 F8
00001990  FF 0C 07 FF 1C 08 FF 0B 07 0E 08 46 FF 12 86 09  |..............Y.|  00 F3 F8 00 E3 F7 00 F4 F8 F1 F7 B9 00 ED 79 F6
000019A0  0A 03 FF 0B 07 0C 08 FF 1F 08 64 12 85 FF 0B 07  |............Z...|  F5 FC 00 F4 F8 F3 F7 00 E0 F7 9B ED 7A 00 F4 F8
000019B0  0B 08 FF 1F 08 32 12 85 FF 04 00 0F 0B FE FF 1D  |.....M.Z........|  F4 F7 00 E0 F7 CD ED 7A 00 FB FF F0 F4 01 00 E2
000019C0  0B 01 FF 04 00 0D 0B 64 FF 12 12 FF 04 00 0D 0B  |................|  F4 FE 00 FB FF F2 F4 9B 00 ED ED 00 FB FF F2 F4
000019D0  78 FF 12 13 FF 04 00 0D 0B 8C FF 1B 0B 12 15 19  |.........S......|  87 00 ED EC 00 FB FF F2 F4 73 00 E4 F4 ED EA E6
000019E0  00 04 FF 00 04 0B 06 05 12 FF 17 13 18 12 12 1D  |................|  FF FB 00 FF FB F4 F9 FA ED 00 E8 EC E7 ED ED E2
000019F0  FF 00 05 05 15 0B 06 FF 17 14 18 15 12 1D FF 00  |................|  00 FF FA FA EA F4 F9 00 E8 EB E7 EA ED E2 00 FF
00001A00  27 FF 1C 1B FF 00 27 06 1A 06 19 06 17 FF 1B 1B  |X.....X.........|  D8 00 E3 E4 00 FF D8 F9 E5 F9 E6 F9 E8 00 E4 E4
00001A10  FF 00 27 0D 19 0A 0C 1A FF 1D 1E 14 12 79 09 0A  |..X.............|  00 FF D8 F2 E6 F5 F3 E5 00 E2 E1 EB ED 86 F6 F5
00001A20  03 FF 00 02 0B 09 0B 05 FF 12 A0 FF 03 03 0B 05  |.........._.....|  FC 00 FF FD F4 F6 F4 FA 00 ED 5F 00 FC FC F4 FA
00001A30  FF 1B 09 FF 00 1C 0B 15 0C 12 FF 12 50 FF 0D 19  |................|  00 E4 F6 00 FF E3 F4 EA F3 ED 00 ED AF 00 F2 E6
00001A40  14 0C 1A 0B 1B FF 1D 1E 14 12 7A 12 7B 09 0A 03  |................|  EB F3 E5 F4 E4 00 E2 E1 EB ED 85 ED 84 F6 F5 FC
00001A50  FF 01 1C FF 1C 15 FF 0D 19 14 0C 1A 0C 1B FF 1D  |................|  00 FE E3 00 E3 EA 00 F2 E6 EB F3 E5 F3 E4 00 E2
00001A60  1E 1E 12 7A 12 7C 1B 17 FF 0C 17 0D 12 0B FF 12  |................|  E1 E1 ED 85 ED 83 E4 E8 00 F3 E8 F2 ED F4 00 ED
00001A70  7D 09 0A 03 FF 0C 17 0D 12 0D FF 12 97 09 0A 03  |............H...|  82 F6 F5 FC 00 F3 E8 F2 ED F2 00 ED 68 F6 F5 FC
00001A80  FF 0C 17 0D 12 0E FF 12 9A 09 0A 03 FF 03 1A 02  |........E.......|  00 F3 E8 F2 ED F1 00 ED 65 F6 F5 FC 00 FC E5 FD
00001A90  0B FF 12 1B FF 0D 16 14 0D 0D FF 0C 12 0C 11 FF  |................|  F4 00 ED E4 00 F2 E9 EB F2 F2 00 F3 ED F3 EE 00
00001AA0  1B 18 FF 00 04 04 1F 0B 1D FF 1D 1E 19 1B 1D FF  |................|  E4 E7 00 FF FB FB E0 F4 E2 00 E2 E1 E6 E4 E2 00
00001AB0  00 1C 0D 12 0B 0B 15 FF 12 51 12 4F 1B 15 FF 00  |................|  FF E3 F2 ED F4 F4 EA 00 ED AE ED B0 E4 EA 00 FF
00001AC0  1C 0D 12 0C 0B 15 FF 12 52 12 4F 1B 15 FF 00 1C  |................|  E3 F2 ED F3 F4 EA 00 ED AD ED B0 E4 EA 00 FF E3
00001AD0  0D 12 0D 0B 15 FF 12 53 12 4F 1B 15 FF 00 1C 0D  |................|  F2 ED F2 F4 EA 00 ED AC ED B0 E4 EA 00 FF E3 F2
00001AE0  12 0E 0B 15 FF 12 54 12 4F 1B 15 FF 0C 17 0D 12  |................|  ED F1 F4 EA 00 ED AB ED B0 E4 EA 00 F3 E8 F2 ED
00001AF0  0C FF 06 12 7E 1D 1E 1E 09 0A 03 FF 00 00 FF 12  |................|  F3 00 F9 ED 81 E2 E1 E1 F6 F5 FC 00 FF FF 00 ED
00001B00  88 06 11 01 1F 0F 0A 1F 06 04 01 FF 00 01 0D 06  |W...............|  77 F9 EE FE E0 F0 F5 E0 F9 FB FE 00 FF FE F2 F9
00001B10  03 0B 0C FF 12 04 FF 00 01 0D 06 01 0B 0C FF 12  |................|  FC F4 F3 00 ED FB 00 FF FE F2 F9 FE F4 F3 00 ED
00001B20  05 FF 00 01 0B 06 0B 0C FF 12 06 09 0A 03 FF 00  |................|  FA 00 FF FE F4 F9 F4 F3 00 ED F9 F6 F5 FC 00 FF
00001B30  03 04 00 0B 05 FF 12 20 09 0A 03 FF 01 17 85 19  |..............Z.|  FC FB FF F4 FA 00 ED DF F6 F5 FC 00 FE E8 7A E6
00001B40  01 17 89 19 17 70 91 19 17 71 97 19 17 71 A3 19  |..V...N...H...\.|  FE E8 76 E6 E8 8F 6E E6 E8 8E 68 E6 E8 8E 5C E6
00001B50  17 71 AE 19 17 FF B9 19 17 FF C3 19 17 FF CC 19  |..q...f...<...3.|  E8 8E 51 E6 E8 00 46 E6 E8 00 3C E6 E8 00 33 E6
00001B60  17 FF D5 19 1D 79 E3 19 1D 79 F1 19 1F 70 FF 19  |..*.............|  E8 00 2A E6 E2 86 1C E6 E2 86 0E E6 E0 8F 00 E6
00001B70  1F 70 05 1A 3E 71 11 1A 70 1A 22 1A 70 1A 2C 1A  |....A.....}...S.|  E0 8F FA E5 C1 8E EE E5 8F E5 DD E5 8F E5 D3 E5
00001B80  70 81 34 1A 71 1F 3E 1A 71 81 51 1A 71 81 57 1A  |.~K...A..~...~..|  8F 7E CB E5 8E E0 C1 E5 8E 7E AE E5 8E 7E A8 E5
00001B90  71 81 69 1A 71 81 75 1A 71 81 81 1A 75 76 8D 1A  |.~...~...~~...R.|  8E 7E 96 E5 8E 7E 8A E5 8E 7E 7E E5 8A 89 72 E5
00001BA0  7B 1F 95 1A 7B 76 A3 1A 81 FF B0 1A 81 FF BF 1A  |..J...\.~.o.~.@.|  84 E0 6A E5 84 89 5C E5 7E 00 4F E5 7E 00 40 E5
00001BB0  81 FF CE 1A 81 FF DD 1A 86 FF EC 1A FF FF FC 1A  |~.1.~.".Y.......|  7E 00 31 E5 7E 00 22 E5 79 00 13 E5 00 00 03 E5
00001BC0  FF FF 0C 1B FF FF 17 1B FF FF 22 1B FF FF 2F 1B  |..........}...P.|  00 00 F3 E4 00 00 E8 E4 00 00 DD E4 00 00 D0 E4
00001BD0  00 60 ED 61 ED 3E DF B9 B3 BE AC B7 B3 B6 B8 B7  |.....A flashligh|  FF 9F 12 9E 12 C1 20 46 4C 41 53 48 4C 49 47 48
00001BE0  AB DF D7 B0 B1 D6 D1 6D FF 3E DF B7 B0 AD AD B6  |t (on)...A horri|  54 20 28 4F 4E 29 2E 92 00 C1 20 48 4F 52 52 49
00001BF0  BD B3 BA DF AC BA AD AF BA B1 AB D8 AC DF B7 BA  |ble serpent's he|  42 4C 45 20 53 45 52 50 45 4E 54 27 53 20 48 45
00001C00  BE BB D1 FF 3E DF AC BE BC AD B6 B9 B6 BC B6 BE  |ad..A sacrificia|  41 44 2E 00 C1 20 53 41 43 52 49 46 49 43 49 41
00001C10  B3 DF BE B3 AB BE AD D1 FF 3E DF AC BA BE D2 B8  |l altar..A sea-g|  4C 20 41 4C 54 41 52 2E 00 C1 20 53 45 41 2D 47
00001C20  AD BA BA B1 DF BA B2 BA AD BE B3 BB DF B1 B0 AC  |reen emerald nos|  52 45 45 4E 20 45 4D 45 52 41 4C 44 20 4E 4F 53
00001C30  BA D1 FF 3E DF B9 B3 BE AC B7 B3 B6 B8 B7 AB DF  |e..A flashlight |  45 2E 00 C1 20 46 4C 41 53 48 4C 49 47 48 54 20
00001C40  D7 B0 B9 B9 D6 D1 FF 2B A8 B0 DF BD B3 B0 B0 BB  |(off)..Two blood|  28 4F 46 46 29 2E 00 D4 57 4F 20 42 4C 4F 4F 44
00001C50  D2 AD BA BB DF AD AA BD A6 DF BA A6 BA AC D1 FF  |-red ruby eyes..|  2D 52 45 44 20 52 55 42 59 20 45 59 45 53 2E 00
00001C60  3E DF BC BE AD A9 BA BB DF AC AE AA BE AD BA DF  |A carved square |  C1 20 43 41 52 56 45 44 20 53 51 55 41 52 45 20
00001C70  AC AB B6 BC B4 D1 FF 3E DF BC A6 B3 B6 B1 BB AD  |stick..A cylindr|  53 54 49 43 4B 2E 00 C1 20 43 59 4C 49 4E 44 52
00001C80  B6 BC BE B3 DF AD B0 BB D1 FF 3E DF AC AF BA BE  |ical rod..A spea|  49 43 41 4C 20 52 4F 44 2E 00 C1 20 53 50 45 41
00001C90  AD DF AB B6 AF D1 FF 3E DF AC B2 BE B3 B3 DF 3E  |r tip..A small A|  52 20 54 49 50 2E 00 C1 20 53 4D 41 4C 4C 20 C1
00001CA0  A5 AB BA BC DF BC BE B3 BA B1 BB BE AD D1 FF 3E  |ztec calendar..A|  5A 54 45 43 20 43 41 4C 45 4E 44 41 52 2E 00 C1
00001CB0  DF BC A6 B3 B6 B1 BB AD B6 BC BE B3 DF AD B0 BB  | cylindrical rod|  20 43 59 4C 49 4E 44 52 49 43 41 4C 20 52 4F 44
00001CC0  DF B6 B1 DF BE DF B7 B0 B3 BA DF B6 B1 DF AB B7  | in a hole in th|  20 49 4E 20 41 20 48 4F 4C 45 20 49 4E 20 54 48
00001CD0  BA DF A8 BE B3 B3 D1 FF 2B B7 BA AD BA DF B6 AC  |e wall..There is|  45 20 57 41 4C 4C 2E 00 D4 48 45 52 45 20 49 53
00001CE0  DF BE DF B7 B0 B3 BA DF B6 B1 DF B0 B1 BA DF A8  | a hole in one w|  20 41 20 48 4F 4C 45 20 49 4E 20 4F 4E 45 20 57
00001CF0  BE B3 B3 D1 FF 3E B1 DF B0 A9 BA AD B7 BA BE BB  |all..An overhead|  41 4C 4C 2E 00 C1 4E 20 4F 56 45 52 48 45 41 44
00001D00  DF AC B6 B8 B1 D1 FF 2B B7 BA AD BA DF B6 AC DF  | sign..There is |  20 53 49 47 4E 2E 00 D4 48 45 52 45 20 49 53 20
00001D10  BE DF B7 AA B2 BE B1 DF AC B4 BA B3 BA AB B0 B1  |a human skeleton|  41 20 48 55 4D 41 4E 20 53 4B 45 4C 45 54 4F 4E
00001D20  DF B3 BA BE B1 B6 B1 B8 DF B6 B1 DF AB B7 BA BC  | leaning in thec|  20 4C 45 41 4E 49 4E 47 20 49 4E 20 54 48 45 43
00001D30  B0 AD B1 BA AD DF B7 B0 B3 BB B6 B1 B8 DF BE DF  |orner holding a |  4F 52 4E 45 52 20 48 4F 4C 44 49 4E 47 20 41 20
00001D40  BC A6 B3 B6 B1 BB AD B6 BC BE B3 DF AD B0 BB D1  |cylindrical rod.|  43 59 4C 49 4E 44 52 49 43 41 4C 20 52 4F 44 2E
00001D50  FF 2B B7 BA AD BA DF B6 AC DF BE DF B7 AA B2 BE  |.There is a huma|  00 D4 48 45 52 45 20 49 53 20 41 20 48 55 4D 41
00001D60  B1 DF AC B4 BA B3 BA AB B0 B1 DF B3 BA BE B1 B6  |n skeleton leani|  4E 20 53 4B 45 4C 45 54 4F 4E 20 4C 45 41 4E 49
00001D70  B1 B8 DF B6 B1 DF AB B7 BA BC B0 AD B1 BA AD D1  |ng in thecorner.|  4E 47 20 49 4E 20 54 48 45 43 4F 52 4E 45 52 2E
00001D80  FF 2B B7 BA AD BA DF B6 AC DF BE B1 DF BA A7 B6  |.There is an exi|  00 D4 48 45 52 45 20 49 53 20 41 4E 20 45 58 49
00001D90  AB DF AB B0 DF AB B7 BA DF B1 B0 AD AB B7 BA BE  |t to the northea|  54 20 54 4F 20 54 48 45 20 4E 4F 52 54 48 45 41
00001DA0  AC AB D1 FF 2B B7 BA AD BA DF B6 AC DF BE DF AC  |st..There is a s|  53 54 2E 00 D4 48 45 52 45 20 49 53 20 41 20 53
00001DB0  B7 BE BB B0 A8 DF B0 B1 DF AB B7 BA DF A8 BE B3  |hadow on the wal|  48 41 44 4F 57 20 4F 4E 20 54 48 45 20 57 41 4C
00001DC0  B3 DF AB B0 DF AB B7 BA 72 B1 B0 AD AB B7 BA BE  |l to the.northea|  4C 20 54 4F 20 54 48 45 8D 4E 4F 52 54 48 45 41
00001DD0  AC AB D1 FF 3E DF AB B0 B1 DF B0 B9 DF BD AD B6  |st..A ton of bri|  53 54 2E 00 C1 20 54 4F 4E 20 4F 46 20 42 52 49
00001DE0  BC B4 AC DF B6 AC DF B3 A6 B6 B1 B8 DF B0 B1 DF  |cks is lying on |  43 4B 53 20 49 53 20 4C 59 49 4E 47 20 4F 4E 20
00001DF0  AB B7 BA DF B9 B3 B0 B0 AD D1 FF 2B B7 BA AD BA  |the floor..There|  54 48 45 20 46 4C 4F 4F 52 2E 00 D4 48 45 52 45
00001E00  DF B6 AC DF BE DF A8 B0 B0 BB BA B1 D2 B3 B6 B4  | is a wooden-lik|  20 49 53 20 41 20 57 4F 4F 44 45 4E 2D 4C 49 4B
00001E10  BA DF BB B0 B0 AD DF AB B0 DF AB B7 BA DF BA BE  |e door to the ea|  45 20 44 4F 4F 52 20 54 4F 20 54 48 45 20 45 41
00001E20  AC AB D1 FF 2B B7 BA AD BA DF B6 AC DF BE B1 DF  |st..There is an |  53 54 2E 00 D4 48 45 52 45 20 49 53 20 41 4E 20
00001E30  BA A7 B6 AB DF AB B0 DF AB B7 BA DF BA BE AC AB  |exit to the east|  45 58 49 54 20 54 4F 20 54 48 45 20 45 41 53 54
00001E40  DF AB B7 AD B0 AA B8 B7 72 A8 B7 BE AB DF A8 BE  | through.what wa20|  20 54 48 52 4F 55 47 48 8D 57 48 41 54 20 57 41
00001E50  AC DF B0 B1 BC BA DF AB B7 BA DF A8 B0 B0 BB BA  |s once the woode|  53 20 4F 4E 43 45 20 54 48 45 20 57 4F 4F 44 45
00001E60  B1 DF BB B0 B0 AD D1 FF 2B B7 BA AD BA DF B6 AC  |n door..There is|  4E 20 44 4F 4F 52 2E 00 D4 48 45 52 45 20 49 53
00001E70  DF BE B1 DF BA A7 B6 AB DF AB B0 DF AB B7 BA DF  | an exit to the |  20 41 4E 20 45 58 49 54 20 54 4F 20 54 48 45 20
00001E80  A8 BA AC AB DF AB B7 AD B0 AA B8 B7 72 A8 B7 BE  |west through.wha|  57 45 53 54 20 54 48 52 4F 55 47 48 8D 57 48 41
00001E90  AB DF A8 BE AC DF B0 B1 BC BA DF AB B7 BA DF A8  |t was once the w|  54 20 57 41 53 20 4F 4E 43 45 20 54 48 45 20 57
00001EA0  B0 B0 BB BA B1 DF BB B0 B0 AD D1 FF 2B B7 BA AD  |ooden door..Ther|  4F 4F 44 45 4E 20 44 4F 4F 52 2E 00 D4 48 45 52
00001EB0  BA DF B6 AC DF BE DF A8 B0 B0 BB BA B1 D2 B3 B6  |e is a wooden-li|  45 20 49 53 20 41 20 57 4F 4F 44 45 4E 2D 4C 49
00001EC0  B4 BA DF BB B0 B0 AD DF AB B0 DF AB B7 BA DF A8  |ke door to the w|  4B 45 20 44 4F 4F 52 20 54 4F 20 54 48 45 20 57
00001ED0  BA AC AB D1 FF 2B B7 BA AD BA DF B6 AC DF BE DF  |est..There is a |  45 53 54 2E 00 D4 48 45 52 45 20 49 53 20 41 20
00001EE0  AC AF BE BC BA AC AA B6 AB DF B7 BE B1 B8 B6 B1  |spacesuit hangin|  53 50 41 43 45 53 55 49 54 20 48 41 4E 47 49 4E
00001EF0  B8 DF B0 B1 DF B0 B1 BA DF B0 B9 72 AB B7 BA DF  |g on one of.the |  47 20 4F 4E 20 4F 4E 45 20 4F 46 8D 54 48 45 20
00001F00  B7 B0 B0 B4 AC D1 DF DF 36 AB DF B3 B0 B0 B4 AC  |hooks.  It looks|  48 4F 4F 4B 53 2E 20 20 C9 54 20 4C 4F 4F 4B 53
00001F10  DF B3 B6 B4 BA DF AB B7 BA DF AC AA B6 AB 72 B2  | like the suit.m|  20 4C 49 4B 45 20 54 48 45 20 53 55 49 54 8D 4D
00001F20  B6 B8 B7 AB DF B9 B6 AB DF A6 B0 AA D1 FF 3E DF  |ight fit you..A |  49 47 48 54 20 46 49 54 20 59 4F 55 2E 00 C1 20
00001F30  AC AF BE BC BA AC AA B6 AB DF B0 B9 DF A6 B0 AA  |spacesuit of you|  53 50 41 43 45 53 55 49 54 20 4F 46 20 59 4F 55
00001F40  AD DF AC B6 A5 BA D1 FF 3E DF AC AF BE BC BA AC  |r size..A spaces|  52 20 53 49 5A 45 2E 00 C1 20 53 50 41 43 45 53
00001F50  AA B6 AB DF B3 A6 B6 B1 B8 DF B0 B1 DF AB B7 BA  |uit lying on the|  55 49 54 20 4C 59 49 4E 47 20 4F 4E 20 54 48 45
00001F60  DF BE B3 AB BE AD D1 FF 3E DF AF BE B6 AD DF B0  | altar..A pair o|  20 41 4C 54 41 52 2E 00 C1 20 50 41 49 52 20 4F
00001F70  B9 DF BD B0 B0 AB AC D1 FF 3E DF B7 BA B3 B2 BA  |f boots..A helme|  46 20 42 4F 4F 54 53 2E 00 C1 20 48 45 4C 4D 45
00001F80  AB DF A8 B6 AB B7 DF BE DF B8 B0 B3 BB DF B9 BE  |t with a gold fa|  54 20 57 49 54 48 20 41 20 47 4F 4C 44 20 46 41
00001F90  BC BA D1 FF 2B B7 BA DF AC AE AA BE AD BA DF AC  |ce..The square s|  43 45 2E 00 D4 48 45 20 53 51 55 41 52 45 20 53
00001FA0  AB B6 BC B4 DF B1 B0 A8 DF B2 BE B4 BA AC DF BE  |tick now makes a|  54 49 43 4B 20 4E 4F 57 20 4D 41 4B 45 53 20 41
00001FB0  DF AF BA AD B9 BA BC AB 72 B7 BE B1 BB B3 BA DF  | perfect.handle |  20 50 45 52 46 45 43 54 8D 48 41 4E 44 4C 45 20
00001FC0  B6 B1 AC B6 BB BA DF AB B7 BA DF AD BA BC BA AF  |inside the recep|  49 4E 53 49 44 45 20 54 48 45 20 52 45 43 45 50
00001FD0  AB BE BC B3 BA D1 FF 3E DF AC B2 BE B3 B3 DF AF  |tacle..A small p|  54 41 43 4C 45 2E 00 C1 20 53 4D 41 4C 4C 20 50
00001FE0  B3 BE AB B6 B1 AA B2 DF BD BE AD D1 FF 3E B1 DF  |latinum bar..An |  4C 41 54 49 4E 55 4D 20 42 41 52 2E 00 C1 4E 20
00001FF0  B0 AF BA B1 DF AB B0 B0 B3 BD B0 A7 D1 FF 3E DF  |open toolbox..A |  4F 50 45 4E 20 54 4F 4F 4C 42 4F 58 2E 00 C1 20
00002000  AC B2 BE B3 B3 DF B8 B0 B3 BB DF BC AA BD BA DF  |small gold cube |  53 4D 41 4C 4C 20 47 4F 4C 44 20 43 55 42 45 20
00002010  B6 AC DF AC B6 AB AB B6 B1 B8 DF B6 B1 DF AB B7  |is sitting in th|  49 53 20 53 49 54 54 49 4E 47 20 49 4E 20 54 48
00002020  BA 72 BC BA B1 AB BA AD DF B0 B9 DF AB B7 BA DF  |e.center of the |  45 8D 43 45 4E 54 45 52 20 4F 46 20 54 48 45 20
00002030  BC B0 B3 AA B2 B1 D1 FF 3E DF AC B2 BE B3 B3 DF  |column..A small |  43 4F 4C 55 4D 4E 2E 00 C1 20 53 4D 41 4C 4C 20
00002040  B8 B0 B3 BB DF BC AA BD BA D1 FF 3E DF BB B0 B0  |gold cube..A doo|  47 4F 4C 44 20 43 55 42 45 2E 00 C1 20 44 4F 4F
00002050  AD DF B0 B1 DF AB B7 BA DF AC B6 BB BA DF B0 B9  |r on the side of|  52 20 4F 4E 20 54 48 45 20 53 49 44 45 20 4F 46
00002060  DF AB B7 BA DF AC B7 B6 AF D1 FF 3E DF AF B3 BE  | the ship..A pla|  20 54 48 45 20 53 48 49 50 2E 00 C1 20 50 4C 41
00002070  AB B6 B1 AA B2 DF BD BE AD DF B3 A6 B6 B1 B8 DF  |tinum bar lying |  54 49 4E 55 4D 20 42 41 52 20 4C 59 49 4E 47 20
00002080  B0 B1 DF AB B7 BA DF BC B0 B3 AA B2 B1 D1 FF 3E  |on the column..A|  4F 4E 20 54 48 45 20 43 4F 4C 55 4D 4E 2E 00 C1
00002090  DF AC B3 BA BA AF B6 B1 B8 DF BE B3 B6 BA B1 D1  | sleeping alien.|  20 53 4C 45 45 50 49 4E 47 20 41 4C 49 45 4E 2E
000020A0  FF 3E B1 DF BE B3 B6 BA B1 D1 FF 2B B7 BA DF BE  |.An alien..The a|  00 C1 4E 20 41 4C 49 45 4E 2E 00 D4 48 45 20 41
000020B0  B3 B6 BA B1 DF B3 A6 B6 B1 B8 DF B0 B1 DF AB B7  |lien lying on th|  4C 49 45 4E 20 4C 59 49 4E 47 20 4F 4E 20 54 48
000020C0  BA DF BC B0 AB D1 FF 2B B7 BA DF BE B3 B6 BA B1  |e cot..The alien|  45 20 43 4F 54 2E 00 D4 48 45 20 41 4C 49 45 4E
000020D0  DF B3 A6 B6 B1 B8 DF B0 B1 DF AB B7 BA DF AB BE  | lying on the ta|  20 4C 59 49 4E 47 20 4F 4E 20 54 48 45 20 54 41
000020E0  BD B3 BA D1 FF 3E DF BC AA BD BA DF B6 AC DF B6  |ble..A cube is i|  42 4C 45 2E 00 C1 20 43 55 42 45 20 49 53 20 49
000020F0  B1 AC BA AD AB BA BB DF B6 B1 DF AB B7 BA DF BB  |nserted in the d|  4E 53 45 52 54 45 44 20 49 4E 20 54 48 45 20 44
00002100  B0 B0 AD D1 FF 3E B1 DF BE B3 B6 BA B1 DF B3 A6  |oor..An alien ly|  4F 4F 52 2E 00 C1 4E 20 41 4C 49 45 4E 20 4C 59
00002110  B6 B1 B8 DF B0 B1 DF AB B7 BA DF BC B0 B1 AC B0  |ing on the conso|  49 4E 47 20 4F 4E 20 54 48 45 20 43 4F 4E 53 4F
00002120  B3 BA DF AC BA BE AB D1 FF 3E DF B7 BA BE B3 AB  |le seat..A healt|  4C 45 20 53 45 41 54 2E 00 C1 20 48 45 41 4C 54
00002130  B7 A6 DF BE B2 BE AD BE B1 AB B7 DF AF B3 BE B1  |hy amaranth plan|  48 59 20 41 4D 41 52 41 4E 54 48 20 50 4C 41 4E
00002140  AB D1 FF D1 1B E9 1B 04 1C 19 1C 33 1C 47 1C 60  |t..........L....|  54 2E 00 2E E4 16 E4 FB E3 E6 E3 CC E3 B8 E3 9F
00002150  1C 77 1C 8A 1C 97 1C AF 1C D8 1C F5 1C 07 1D 51  |...U.H.p.'......|  E3 88 E3 75 E3 68 E3 50 E3 27 E3 0A E3 F8 E2 AE
00002160  1D 81 1D A4 1D D4 1D FB 1D 24 1E 68 1E AC 1E D5  |.~.[.+...{...s.*|  E2 7E E2 5B E2 2B E2 04 E2 DB E1 97 E1 53 E1 2A
00002170  1E 2E 1F 48 1F 68 1F 79 1F 94 1F D7 1F ED 1F FE  |.Q.......K.(....|  E1 D1 E0 B7 E0 97 E0 86 E0 6B E0 28 E0 12 E0 01
00002180  1F 38 20 4B 20 6B 20 8F 20 A1 20 AB 20 C7 20 E5  |.G.....P.^.t.8..|  E0 C7 DF B4 DF 94 DF 70 DF 5E DF 54 DF 38 DF 1A
00002190  20 05 21 29 21 DF DF DF DF 60 2C BA BC AD BA AB  |..~V~    .Secret|  DF FA DE D6 DE 20 20 20 20 9F D3 45 43 52 45 54
000021A0  AC DF B0 B9 DF AB B7 BA DF 2F A6 AD BE B2 B6 BB  |s of the Pyramid|  53 20 4F 46 20 54 48 45 20 D0 59 52 41 4D 49 44
000021B0  DF B0 B9 DF 33 B6 B8 B7 AB FA 72 D7 A8 AD B6 AB  | of Light..(writ|  20 4F 46 20 CC 49 47 48 54 05 8D 28 57 52 49 54
000021C0  AB BA B1 DF BD A6 DF 28 BE B3 AB BA AD DF 3D BE  |ten by Walter Ba|  54 45 4E 20 42 59 20 D7 41 4C 54 45 52 20 C2 41
000021D0  AB AB B6 AC AB BA B3 B3 BE D2 3C B0 AF A6 AD B6  |ttistella-Copyri|  54 54 49 53 54 45 4C 4C 41 2D C3 4F 50 59 52 49
000021E0  B8 B7 AB CE C6 C7 CA DF 38 30 33 3B 5F 3B 36 2C  |ght1985 GOLD.DIS|  47 48 54 31 39 38 35 20 C7 CF CC C4 A0 C4 C9 D3
000021F0  34 DF 36 B1 BC D1 DF D2 DF 3B B6 AC AB AD B6 BD  |K Inc. - Distrib|  CB 20 C9 4E 43 2E 20 2D 20 C4 49 53 54 52 49 42
00002200  AA AB BA BB DF BD A6 72 33 BE B6 B1 B8 DF 32 BE  |uted by.Laing Ma|  55 54 45 44 20 42 59 8D CC 41 49 4E 47 20 CD 41
00002210  AD B4 BA AB B6 B1 B8 DF 33 AB BB D1 D2 DF AA AC  |rketing Ltd.- us|  52 4B 45 54 49 4E 47 20 CC 54 44 2E 2D 20 55 53
00002220  B6 B1 B8 DF 3C B0 BB BA A8 AD B6 AB BA AD 72 3C  |ing Codewriter.C|  49 4E 47 20 C3 4F 44 45 57 52 49 54 45 52 8D C3
00002230  B0 AD AF B0 AD BE AB B6 B0 B1 D8 AC DF 3E BB A9  |orporation's Adv|  4F 52 50 4F 52 41 54 49 4F 4E 27 53 20 C1 44 56
00002240  BA B1 AB AA AD BA DF 28 AD B6 AB BA AD DF 2F AD  |enture Writer Pr|  45 4E 54 55 52 45 20 D7 52 49 54 45 52 20 D0 52
00002250  B0 B8 AD BE B2 D1 D6 72 72 2B B7 B6 AC DF B8 BE  |ogram.)..This ga|  4F 47 52 41 4D 2E 29 8D 8D D4 48 49 53 20 47 41
00002260  B2 BA DF AA B1 BB BA AD AC AB BE B1 BB AC DF B0  |me understands o|  4D 45 20 55 4E 44 45 52 53 54 41 4E 44 53 20 4F
00002270  A9 BA AD DF CE CF CF DF A8 B0 AD BB AC D1 72 26  |ver 100 words..Y|  56 45 52 20 31 30 30 20 57 4F 52 44 53 2E 8D D9
00002280  B0 AA DF BC BE B1 DF BA B1 AB BA AD DF BE DF BC  |ou can enter a c|  4F 55 20 43 41 4E 20 45 4E 54 45 52 20 41 20 43
00002290  B0 B2 B2 BE B1 BB DF BE B1 A6 AB B6 B2 BA DF A6  |ommand anytime y|  4F 4D 4D 41 4E 44 20 41 4E 59 54 49 4D 45 20 59
000022A0  B0 AA DF AC BA BA 72 AB B7 BA DF ED C1 6D DF AF  |ou see.the .>. p|  4F 55 20 53 45 45 8D 54 48 45 20 12 3E 92 20 50
000022B0  AD B0 B2 AF AB D1 DF 28 B0 AD BB AC DF BE AD BA  |rompt. Words are|  52 4F 4D 50 54 2E 20 D7 4F 52 44 53 20 41 52 45
000022C0  DF BC B0 B1 AC B6 BB BA AD BA BB DF AB B0 72 BD  | considered to.b|  20 43 4F 4E 53 49 44 45 52 45 44 20 54 4F 8D 42
000022D0  BA DF CB DF BC B7 BE AD BE BC AB BA AD AC DF B3  |e 4 characters l|  45 20 34 20 43 48 41 52 41 43 54 45 52 53 20 4C
000022E0  B0 B1 B8 D3 DF B7 BA B1 BC BA DF 39 33 3E 2C DF  |ong, hence FLAS |  4F 4E 47 2C 20 48 45 4E 43 45 20 C6 CC C1 D3 20
000022F0  B6 AC DF AB B7 BA 72 AC BE B2 BA DF BE AC DF 39  |is the.same as F|  49 53 20 54 48 45 8D 53 41 4D 45 20 41 53 20 C6
00002300  33 3E 2C 37 33 36 38 37 2B D1 DF 3B B6 AD BA BC  |LASHLIGHT. Direc|  CC C1 D3 C8 CC C9 C7 C8 D4 2E 20 C4 49 52 45 43
00002310  AB B6 B0 B1 AC DF BE AD BA 72 BA B1 AB BA AD BA  |tions are.entere|  54 49 4F 4E 53 20 41 52 45 8D 45 4E 54 45 52 45
00002320  BB DF AA AC B6 B1 B8 DF B3 BA AB AB BA AD DF BC  |d using letter c|  44 20 55 53 49 4E 47 20 4C 45 54 54 45 52 20 43
00002330  B0 B2 B2 BE B1 BB AC C5 DF B6 BA D1 D3 DF 3A 72  |ommands: ie., E.|  4F 4D 4D 41 4E 44 53 3A 20 49 45 2E 2C 20 C5 8D
00002340  B9 B0 AD DF BA BE AC AB DF B0 AD DF 2C 28 DF B9  |for east or SW f|  46 4F 52 20 45 41 53 54 20 4F 52 20 D3 D7 20 46
00002350  B0 AD DF AC B0 AA AB B7 A8 BA AC AB D1 DF DF 2E  |or southwest.  Q|  4F 52 20 53 4F 55 54 48 57 45 53 54 2E 20 20 D1
00002360  2A 36 2B 5F A8 B6 B3 B3 BA B1 BB DF AB B7 BA DF  |UIT.willend the |  D5 C9 D4 A0 57 49 4C 4C 45 4E 44 20 54 48 45 20
00002370  B8 BE B2 BA D1 DF 2C 3E 29 3A DF A8 B6 B3 B3 DF  |game. SAVE will |  47 41 4D 45 2E 20 D3 C1 D6 C5 20 57 49 4C 4C 20
00002380  AC BE A9 BA DF AB B7 BA DF B8 BE B2 BA DF AB B0  |save the game to|  53 41 56 45 20 54 48 45 20 47 41 4D 45 20 54 4F
00002390  BB B6 AC B4 DF B0 AD DF AB BE AF BA DF BE B1 BB  |disk or tape and|  44 49 53 4B 20 4F 52 20 54 41 50 45 20 41 4E 44
000023A0  DF 33 30 3E 3B DF A8 B6 B3 B3 DF AD BA B3 B0 BE  | LOAD will reloa|  20 CC CF C1 C4 20 57 49 4C 4C 20 52 45 4C 4F 41
000023B0  BB DF B6 AB D1 72 2B B0 DF AF B6 BC B4 DF AA AF  |d it..To pick up|  44 20 49 54 2E 8D D4 4F 20 50 49 43 4B 20 55 50
000023C0  DF BE B1 DF B0 BD B5 BA BC AB D3 DF BA B1 AB BA  | an object, ente|  20 41 4E 20 4F 42 4A 45 43 54 2C 20 45 4E 54 45
000023D0  AD DF 2B 3E 34 3A 72 B0 BD B5 BA BC AB DF B0 AD  |r TAKE.object or|  52 20 D4 C1 CB C5 8D 4F 42 4A 45 43 54 20 4F 52
000023E0  DF 38 3A 2B DF B0 BD B5 BA BC AB D1 DF 2C B6 B2  | GET object. Sim|  20 C7 C5 D4 20 4F 42 4A 45 43 54 2E 20 D3 49 4D
000023F0  B6 B3 BE AD B3 A6 D3 DF 3B 2D 30 2F 72 B0 BD B5  |ilarly, DROP.obj|  49 4C 41 52 4C 59 2C 20 C4 D2 CF D0 8D 4F 42 4A
00002400  BA BC AB DF A8 B6 B3 B3 DF BB AD B0 AF DF AB B7  |ect will drop th|  45 43 54 20 57 49 4C 4C 20 44 52 4F 50 20 54 48
00002410  BA DF B0 BD B5 BA BC AB D1 DF 2B B7 BA AD BA DF  |e object. There |  45 20 4F 42 4A 45 43 54 2E 20 D4 48 45 52 45 20
00002420  BE AD BA DF BE B1 AA B2 BD BA AD DF B0 B9 DF A8  |are anumber of w|  41 52 45 20 41 4E 55 4D 42 45 52 20 4F 46 20 57
00002430  BE A6 AC DF AB B0 DF BB B0 DF A9 BE AD B6 B0 AA  |ays to do variou|  41 59 53 20 54 4F 20 44 4F 20 56 41 52 49 4F 55
00002440  AC DF AB B7 B6 B1 B8 AC D3 72 B6 B9 DF AB B7 BA  |s things,.if the|  53 20 54 48 49 4E 47 53 2C 8D 49 46 20 54 48 45
00002450  DF B8 BE B2 BA DF BB B0 BA AC B1 D8 AB DF AA B1  | game doesn't un|  20 47 41 4D 45 20 44 4F 45 53 4E 27 54 20 55 4E
00002460  BB BA AD AC AB BE B1 BB DF AB B7 BA 72 BC B0 B2  |derstand the.com|  44 45 52 53 54 41 4E 44 20 54 48 45 8D 43 4F 4D
00002470  B2 BE B1 BB D3 DF A6 B0 AA DF AC B7 B0 AA B3 BB  |mand, you should|  4D 41 4E 44 2C 20 59 4F 55 20 53 48 4F 55 4C 44
00002480  DF AB AD A6 DF AB B0 DF AD BA AF B7 AD BE AC BA  | try to rephrase|  20 54 52 59 20 54 4F 20 52 45 50 48 52 41 53 45
00002490  DF B6 AB D1 DF 39 B0 AD DF BA A7 BE B2 AF B3 BA  | it. For example|  20 49 54 2E 20 C6 4F 52 20 45 58 41 4D 50 4C 45
000024A0  D3 DF 30 31 5F 39 33 3E 2C 37 33 36 38 37 2B D3  |, ON.FLASHLIGHT,|  2C 20 CF CE A0 C6 CC C1 D3 C8 CC C9 C7 C8 D4 2C
000024B0  2B 2A 2D 31 5F 30 31 DF 2B 37 3A 72 39 33 3E 2C  |TURN.ON THE.FLAS|  D4 D5 D2 CE A0 CF CE 20 D4 C8 C5 8D C6 CC C1 D3
000024C0  37 33 36 38 37 2B DF BE B1 BB DF 39 33 3E 2C 37  |HLIGHT and FLASH|  C8 CC C9 C7 C8 D4 20 41 4E 44 20 C6 CC C1 D3 C8
000024D0  33 36 38 37 2B 5F 30 31 DF A8 B6 B3 B3 DF BE B3  |LIGHT.ON will al|  CC C9 C7 C8 D4 A0 CF CE 20 57 49 4C 4C 20 41 4C
000024E0  B3 72 AB AA AD B1 DF B0 B1 DF AB B7 BA DF B9 B3  |l.turn on the fl|  4C 8D 54 55 52 4E 20 4F 4E 20 54 48 45 20 46 4C
000024F0  BE AC B7 B3 B6 B8 B7 AB D1 FF 2B B7 BA AD BA DF  |ashlight..There |  41 53 48 4C 49 47 48 54 2E 00 D4 48 45 52 45 20
00002500  BE AD BA DF BE DF B1 AA B2 BD BA AD DF B0 B9 DF  |are a number of |  41 52 45 20 41 20 4E 55 4D 42 45 52 20 4F 46 20
00002510  AC B2 BE B3 B3 DF BE B3 AB BE AD AC 72 AC AA AD  |small altars.sur|  53 4D 41 4C 4C 20 41 4C 54 41 52 53 8D 53 55 52
00002520  AD B0 AA B1 BB B6 B1 B8 DF BE DF AD BE AB B7 BA  |rounding a rathe|  52 4F 55 4E 44 49 4E 47 20 41 20 52 41 54 48 45
00002530  AD DF B3 BE AD B8 BA D3 DF BA B3 BE BD B0 AD BE  |r large, elabora|  52 20 4C 41 52 47 45 2C 20 45 4C 41 42 4F 52 41
00002540  AB BA B3 A6 72 B0 AD B1 BE B2 BA B1 AB BA BB DF  |tely.ornamented |  54 45 4C 59 8D 4F 52 4E 41 4D 45 4E 54 45 44 20
00002550  BE B3 AB BE AD D3 DF BA BE BC B7 DF B2 BE BB BA  |altar, each made|  41 4C 54 41 52 2C 20 45 41 43 48 20 4D 41 44 45
00002560  DF B0 B9 DF AF B0 B3 B6 AC B7 BA BB DF 72 B8 AD  | of polished .gr|  20 4F 46 20 50 4F 4C 49 53 48 45 44 20 8D 47 52
00002570  BE B1 B6 AB BA D1 72 72 2B B7 BA DF BC BA B1 AB  |anite...The cent|  41 4E 49 54 45 2E 8D 8D D4 48 45 20 43 45 4E 54
00002580  AD BE B3 DF BE B3 AB BE AD DF B7 BE AC DF BE DF  |ral altar has a |  52 41 4C 20 41 4C 54 41 52 20 48 41 53 20 41 20
00002590  AC BC AA B3 AF AB BA BB 72 AC BA AD AF BA B1 AB  |sculpted.serpent|  53 43 55 4C 50 54 45 44 8D 53 45 52 50 45 4E 54
000025A0  D8 AC DF B7 BA BE BB DF BE AB DF B0 B1 BA DF BA  |'s head at one e|  27 53 20 48 45 41 44 20 41 54 20 4F 4E 45 20 45
000025B0  B1 BB DF BE B1 BB DF BE DF BB AD BE B8 B0 B1 D8  |nd and a dragon'|  4E 44 20 41 4E 44 20 41 20 44 52 41 47 4F 4E 27
000025C0  AC AB BE B6 B3 DF BE AB DF AB B7 BA DF B0 AB B7  |stail at the oth|  53 54 41 49 4C 20 41 54 20 54 48 45 20 4F 54 48
000025D0  BA AD DF BA B1 BB DF A8 B6 AB B7 DF AB B7 BA DF  |er end with the |  45 52 20 45 4E 44 20 57 49 54 48 20 54 48 45 20
000025E0  BD B0 BB A6 72 B9 B0 AD B2 B6 B1 B8 DF BE DF AC  |body.forming a s|  42 4F 44 59 8D 46 4F 52 4D 49 4E 47 20 41 20 53
000025F0  BE BC AD B6 B9 B6 BC B6 BE B3 DF AB BE BD B3 BA  |acrificial table|  41 43 52 49 46 49 43 49 41 4C 20 54 41 42 4C 45
00002600  D1 DF 2B B7 BA DF B7 BA BE BB 72 B7 BE AC DF BA  |. The head.has e|  2E 20 D4 48 45 20 48 45 41 44 8D 48 41 53 20 45
00002610  A6 BA AC DF AB B7 BE AB DF BE AD BA DF BD B3 B0  |yes that are blo|  59 45 53 20 54 48 41 54 20 41 52 45 20 42 4C 4F
00002620  B0 BB D2 AD BA BB DF AD AA BD B6 BA AC DF BE B1  |od-red rubies an|  4F 44 2D 52 45 44 20 52 55 42 49 45 53 20 41 4E
00002630  BB 72 BE DF B1 B0 AC BA DF AB B7 BE AB DF B6 AC  |d.a nose that is|  44 8D 41 20 4E 4F 53 45 20 54 48 41 54 20 49 53
00002640  DF BE DF AC BA BE D2 B8 AD BA BA B1 DF BA B2 BA  | a sea-green eme|  20 41 20 53 45 41 2D 47 52 45 45 4E 20 45 4D 45
00002650  AD BE B3 BB D1 FF 26 B0 AA DF BE AD BA DF AC AB  |rald..You are st|  52 41 4C 44 2E 00 D9 4F 55 20 41 52 45 20 53 54
00002660  BE B1 BB B6 B1 B8 DF B0 B1 DF AD B0 AA B8 B7 DF  |anding on rough |  41 4E 44 49 4E 47 20 4F 4E 20 52 4F 55 47 48 20
00002670  B8 AD B0 AA B1 BB DF B6 B1 DF BE 72 AD BA BC AB  |ground in a.rect|  47 52 4F 55 4E 44 20 49 4E 20 41 8D 52 45 43 54
00002680  BE B1 B8 AA B3 BE AD DF AD B0 B0 B2 D1 DF 2B B7  |angular room. Th|  41 4E 47 55 4C 41 52 20 52 4F 4F 4D 2E 20 D4 48
00002690  BA AD BA DF BE AD BA DF BE DF B1 AA B2 BD BA AD  |ere are a number|  45 52 45 20 41 52 45 20 41 20 4E 55 4D 42 45 52
000026A0  DF B0 B9 72 B0 BD B5 BA BC AB AC DF BE B3 B3 DF  | of.objects all |  20 4F 46 8D 4F 42 4A 45 43 54 53 20 41 4C 4C 20
000026B0  B0 A9 BA AD DF AB B7 BA DF B9 B3 B0 B0 AD D1 DF  |over the floor. |  4F 56 45 52 20 54 48 45 20 46 4C 4F 4F 52 2E 20
000026C0  3E DF BB BE AD B4 72 BC B6 AD BC AA B3 BE AD DF  |A dark.circular |  C1 20 44 41 52 4B 8D 43 49 52 43 55 4C 41 52 20
000026D0  AF BE AC AC BE B8 BA DF BB BA AC BC BA B1 BB AC  |passage descends|  50 41 53 53 41 47 45 20 44 45 53 43 45 4E 44 53
000026E0  DF AB B0 DF AB B7 BA DF B1 B0 AD AB B7 72 BE B1  | to the north.an|  20 54 4F 20 54 48 45 20 4E 4F 52 54 48 8D 41 4E
000026F0  BB DF AC AB BA BA AF DF AC AB BE B6 AD AC DF BE  |d steep stairs a|  44 20 53 54 45 45 50 20 53 54 41 49 52 53 20 41
00002700  AC BC BA B1 BB DF BD BA B7 B6 B1 BB DF A6 B0 AA  |scend behind you|  53 43 45 4E 44 20 42 45 48 49 4E 44 20 59 4F 55
00002710  D1 FF 26 B0 AA DF BE AD BA DF B6 B1 DF BE DF B1  |..You are in a n|  2E 00 D9 4F 55 20 41 52 45 20 49 4E 20 41 20 4E
00002720  B0 AD AB B7 D0 AC B0 AA AB B7 DF BB BE AD B4 DF  |orth/south dark |  4F 52 54 48 2F 53 4F 55 54 48 20 44 41 52 4B 20
00002730  AB AA B1 B1 BA B3 D1 72 3D A6 DF AB B7 BA DF B3  |tunnel..By the l|  54 55 4E 4E 45 4C 2E 8D C2 59 20 54 48 45 20 4C
00002740  B6 B8 B7 AB DF B0 B9 DF A6 B0 AA AD DF B9 B3 BE  |ight of your fla|  49 47 48 54 20 4F 46 20 59 4F 55 52 20 46 4C 41
00002750  AC B7 B3 B6 B8 B7 AB D3 DF A6 B0 AA DF BC BE B1  |shlight, you can|  53 48 4C 49 47 48 54 2C 20 59 4F 55 20 43 41 4E
00002760  AC BA BA DF BE DF AD B0 AA B1 BB DF BC B6 AD BC  |see a round circ|  53 45 45 20 41 20 52 4F 55 4E 44 20 43 49 52 43
00002770  B3 BA DF BA AB BC B7 BA BB DF B6 B1 AB B0 DF AB  |le etched into t|  4C 45 20 45 54 43 48 45 44 20 49 4E 54 4F 20 54
00002780  B7 BA DF AC AB B0 B1 BA B9 B3 B0 B0 AD D1 DF 2A  |he stonefloor. U|  48 45 20 53 54 4F 4E 45 46 4C 4F 4F 52 2E 20 D5
00002790  AF B0 B1 DF BC B3 B0 AC BA AD DF BA A7 BE B2 B6  |pon closer exami|  50 4F 4E 20 43 4C 4F 53 45 52 20 45 58 41 4D 49
000027A0  B1 BE AB B6 B0 B1 D3 DF A6 B0 AA 72 AD BA BE B3  |nation, you.real|  4E 41 54 49 4F 4E 2C 20 59 4F 55 8D 52 45 41 4C
000027B0  B6 A5 BA DF AB B7 BE AB DF B6 AB DF B6 AC DF BE  |ize that it is a|  49 5A 45 20 54 48 41 54 20 49 54 20 49 53 20 41
000027C0  BC AB AA BE B3 B3 A6 DF BE DF AF BA AD B9 BA BC  |ctually a perfec|  43 54 55 41 4C 4C 59 20 41 20 50 45 52 46 45 43
000027D0  AB B3 A6 72 AD B0 AA B1 BB DF AC AB B0 B1 BA DF  |tly.round stone |  54 4C 59 8D 52 4F 55 4E 44 20 53 54 4F 4E 45 20
000027E0  A8 B7 B6 BC B7 DF BA A7 BE BC AB B3 A6 DF B9 B6  |which exactly fi|  57 48 49 43 48 20 45 58 41 43 54 4C 59 20 46 49
000027F0  AB AC DF BE DF AD B0 AA B1 BB 72 B7 B0 B3 BA DF  |ts a round.hole |  54 53 20 41 20 52 4F 55 4E 44 8D 48 4F 4C 45 20
00002800  B6 B1 DF AB B7 BA DF B9 B3 B0 B0 AD DE FF 26 B0  |in the floor!.Yo|  49 4E 20 54 48 45 20 46 4C 4F 4F 52 21 00 D9 4F
00002810  AA DF B7 BE A9 BA DF BA B1 AB BA AD BA BB DF BE  |u have entered a|  55 20 48 41 56 45 20 45 4E 54 45 52 45 44 20 41
00002820  DF B3 BE AD B8 BA DF AD B0 AA B1 BB DF AD B0 B0  | large round roo|  20 4C 41 52 47 45 20 52 4F 55 4E 44 20 52 4F 4F
00002830  B2 D1 DF 36 B9 72 B6 AB DF B7 BE AC DF BE DF BC  |m. If.it has a c|  4D 2E 20 C9 46 8D 49 54 20 48 41 53 20 41 20 43
00002840  BA B6 B3 B6 B1 B8 D3 DF B6 AB DF B2 AA AC AB DF  |eiling, it must |  45 49 4C 49 4E 47 2C 20 49 54 20 4D 55 53 54 20
00002850  BD BA DF B7 B6 B8 B7 DF B9 B0 AD 72 AB B7 BA DF  |be high for.the |  42 45 20 48 49 47 48 20 46 4F 52 8D 54 48 45 20
00002860  B3 B6 B8 B7 AB DF BB B0 BA AC DF B1 B0 AB DF AD  |light does not r|  4C 49 47 48 54 20 44 4F 45 53 20 4E 4F 54 20 52
00002870  BA A9 BA BE B3 DF B6 AB D1 DF 30 B1 DF AB B7 BA  |eveal it. On the|  45 56 45 41 4C 20 49 54 2E 20 CF 4E 20 54 48 45
00002880  72 BC B6 AD BC AA B3 BE AD DF A8 BE B3 B3 D3 DF  |.circular wall, |  8D 43 49 52 43 55 4C 41 52 20 57 41 4C 4C 2C 20
00002890  A6 B0 AA DF AC BA BA DF A9 BE AD B6 B0 AA AC DF  |you see various |  59 4F 55 20 53 45 45 20 56 41 52 49 4F 55 53 20
000028A0  BB AD BE A8 B6 B1 B8 AC C4 BE DF B2 B0 B1 B4 BA  |drawings;a monke|  44 52 41 57 49 4E 47 53 3B 41 20 4D 4F 4E 4B 45
000028B0  A6 D3 DF BE DF BD B6 AD BB DF BE B1 BB DF BE DF  |y, a bird and a |  59 2C 20 41 20 42 49 52 44 20 41 4E 44 20 41 20
000028C0  AC AF B6 BB BA AD D1 DF 3E AC DF A6 B0 AA 72 BE  |spider. As you.a|  53 50 49 44 45 52 2E 20 C1 53 20 59 4F 55 8D 41
000028D0  AC AC B6 B2 B6 B3 BE AB BA DF AB B7 BA DF A9 B6  |ssimilate the vi|  53 53 49 4D 49 4C 41 54 45 20 54 48 45 20 56 49
000028E0  BA A8 D3 DF A6 B0 AA DF AD BA BE B3 B6 A5 BA DF  |ew, you realize |  45 57 2C 20 59 4F 55 20 52 45 41 4C 49 5A 45 20
000028F0  AB B7 BE AB 72 A6 B0 AA DF B7 BE A9 BA DF AC BA  |that.you have se|  54 48 41 54 8D 59 4F 55 20 48 41 56 45 20 53 45
00002900  BA B1 DF AB B7 BA AC BA DF BB AD BE A8 B6 B1 B8  |en these drawing|  45 4E 20 54 48 45 53 45 20 44 52 41 57 49 4E 47
00002910  AC DF BD BA B9 B0 AD BA DF D1 D1 D1 72 B0 B1 DF  |s before ....on |  53 20 42 45 46 4F 52 45 20 2E 2E 2E 8D 4F 4E 20
00002920  BE DF AF B3 BE AB BA BE AA DF B6 B1 DF 2F BA AD  |a plateau in Per|  41 20 50 4C 41 54 45 41 55 20 49 4E 20 D0 45 52
00002930  AA DE 72 72 29 B6 AC B6 BD B3 BA DF AF BE AC AC  |u!..Visible pass|  55 21 8D 8D D6 49 53 49 42 4C 45 20 50 41 53 53
00002940  BE B8 BA AC DF BE AD BA DF AB B0 DF AB B7 BA DF  |ages are to the |  41 47 45 53 20 41 52 45 20 54 4F 20 54 48 45 20
00002950  B1 B0 AD AB B7 D3 72 AC B0 AA AB B7 D3 DF A8 BA  |north,.south, we|  4E 4F 52 54 48 2C 8D 53 4F 55 54 48 2C 20 57 45
00002960  AC AB DF BE B1 BB DF B1 B0 AD AB B7 A8 BA AC AB  |st and northwest|  53 54 20 41 4E 44 20 4E 4F 52 54 48 57 45 53 54
00002970  D1 FF 2B B7 BA AD BA DF B6 AC DF A8 B7 BE AB DF  |..There is what |  2E 00 D4 48 45 52 45 20 49 53 20 57 48 41 54 20
00002980  B3 B0 B0 B4 AC DF B3 B6 B4 BA DF BE DF AF B3 BE  |looks like a pla|  4C 4F 4F 4B 53 20 4C 49 4B 45 20 41 20 50 4C 41
00002990  AB B6 B1 AA B2 72 BE B3 AB BE AD DF A8 B6 AB B7  |tinum.altar with|  54 49 4E 55 4D 8D 41 4C 54 41 52 20 57 49 54 48
000029A0  DF BA B9 B9 BA AD A9 BA AC BC B6 B1 B8 DF B8 B0  | effervescing go|  20 45 46 46 45 52 56 45 53 43 49 4E 47 20 47 4F
000029B0  B3 BB DF B3 B6 B8 B7 AB AC DF B6 B1 72 AB B7 BA  |ld lights in.the|  4C 44 20 4C 49 47 48 54 53 20 49 4E 8D 54 48 45
000029C0  DF BC BA B1 AB BA AD DF B0 B9 DF AB B7 BA DF AD  | center of the r|  20 43 45 4E 54 45 52 20 4F 46 20 54 48 45 20 52
000029D0  B0 B0 B2 DF A8 B6 AB B7 DF AF BE AC AC BE B8 BA  |oom with passage|  4F 4F 4D 20 57 49 54 48 20 50 41 53 53 41 47 45
000029E0  AC 72 B3 BA BE BB B6 B1 B8 DF B1 B0 AD AB B7 BA  |s.leading northe|  53 8D 4C 45 41 44 49 4E 47 20 4E 4F 52 54 48 45
000029F0  BE AC AB DF BE B1 BB DF AC B0 AA AB B7 D1 DF 36  |ast and south. I|  41 53 54 20 41 4E 44 20 53 4F 55 54 48 2E 20 C9
00002A00  AB DF AC BA BA B2 AC 72 AC AB AD BE B1 B8 BA DF  |t seems.strange |  54 20 53 45 45 4D 53 8D 53 54 52 41 4E 47 45 20
00002A10  AB B7 BE AB DF BE B1 DF BE B3 AB BE AD DF A8 B0  |that an altar wo|  54 48 41 54 20 41 4E 20 41 4C 54 41 52 20 57 4F
00002A20  AA B3 BB DF BD BA DF BE B3 B3 DF AB B7 BA 72 A8  |uld be all the.w|  55 4C 44 20 42 45 20 41 4C 4C 20 54 48 45 8D 57
00002A30  BE A6 DF BB B0 A8 B1 DF B7 BA AD BA DF AC B0 DF  |ay down here so |  41 59 20 44 4F 57 4E 20 48 45 52 45 20 53 4F 20
00002A40  B9 BE AD DF BE A8 BE A6 DF B9 AD B0 B2 DF AB B7  |far away from th|  46 41 52 20 41 57 41 59 20 46 52 4F 4D 20 54 48
00002A50  BA DF AB B0 AF 72 B0 B9 DF AB B7 BA DF AF A6 AD  |e top.of the pyr|  45 20 54 4F 50 8D 4F 46 20 54 48 45 20 50 59 52
00002A60  BE B2 B6 BB D1 DF 2B B7 BA DF A8 BE B3 B3 AC DF  |amid. The walls |  41 4D 49 44 2E 20 D4 48 45 20 57 41 4C 4C 53 20
00002A70  B8 B3 B0 A8 DF BB B6 B2 B3 A6 D1 FF 2C AA AD AF  |glow dimly..Surp|  47 4C 4F 57 20 44 49 4D 4C 59 2E 00 D3 55 52 50
00002A80  AD B6 AC BA DF B6 AC DF BE B3 B3 DF AB B7 BE AB  |rise is all that|  52 49 53 45 20 49 53 20 41 4C 4C 20 54 48 41 54
00002A90  DF BC BE B1 DF BB BA AC BC AD B6 BD BA DF A6 B0  | can describe yo|  20 43 41 4E 20 44 45 53 43 52 49 42 45 20 59 4F
00002AA0  AA AD 72 B9 BA BA B3 B6 B1 B8 AC DF BE AD BA DF  |ur.feelings are |  55 52 8D 46 45 45 4C 49 4E 47 53 20 41 52 45 20
00002AB0  A6 B0 AA DF BA B1 AB BA AD DF AB B7 B6 AC DF AD  |you enter this r|  59 4F 55 20 45 4E 54 45 52 20 54 48 49 53 20 52
00002AC0  B0 B0 B2 D1 DF 30 B1 72 B0 B1 BA DF A8 BE B3 B3  |oom. On.one wall|  4F 4F 4D 2E 20 CF 4E 8D 4F 4E 45 20 57 41 4C 4C
00002AD0  DF B0 B9 DF AB B7 B6 AC DF BC B3 BA BE B1 D3 DF  | of this clean, |  20 4F 46 20 54 48 49 53 20 43 4C 45 41 4E 2C 20
00002AE0  A8 B7 B6 AB BA DF AD B0 B0 B2 DF AB B7 BA AD BA  |white room there|  57 48 49 54 45 20 52 4F 4F 4D 20 54 48 45 52 45
00002AF0  72 BE AD BA DF AB B7 AD BA BA DF B7 B0 B0 B4 AC  |.are three hooks|  8D 41 52 45 20 54 48 52 45 45 20 48 4F 4F 4B 53
00002B00  D1 DF 3E DF AF BE AB B7 DF B3 BA BE BB AC DF AA  |. A path leads u|  2E 20 C1 20 50 41 54 48 20 4C 45 41 44 53 20 55
00002B10  AF DF BE B1 BB 72 BE B1 B0 AB B7 BA AD DF BA A7  |p and.another ex|  50 20 41 4E 44 8D 41 4E 4F 54 48 45 52 20 45 58
00002B20  B6 AB AC DF AB B0 DF AB B7 BA DF AC B0 AA AB B7  |its to the south|  49 54 53 20 54 4F 20 54 48 45 20 53 4F 55 54 48
00002B30  A8 BA AC AB D1 FF 2C B0 B2 BA AB B7 B6 B1 B8 DF  |west..Something |  57 45 53 54 2E 00 D3 4F 4D 45 54 48 49 4E 47 20
00002B40  A9 BA AD A6 DF AC AB AD BE B1 B8 BA DF AC AB AD  |very strange str|  56 45 52 59 20 53 54 52 41 4E 47 45 20 53 54 52
00002B50  B6 B4 BA AC DF A6 B0 AA DF BE AC 72 A6 B0 AA DF  |ikes you as.you |  49 4B 45 53 20 59 4F 55 20 41 53 8D 59 4F 55 20
00002B60  BA B1 AB BA AD DF AB B7 B6 AC DF AD B0 B0 B2 D1  |enter this room.|  45 4E 54 45 52 20 54 48 49 53 20 52 4F 4F 4D 2E
00002B70  DF 2B B7 BA AC BA DF AD B0 B0 B2 AC DF BE AD BA  | These rooms are|  20 D4 48 45 53 45 20 52 4F 4F 4D 53 20 41 52 45
00002B80  72 A9 BA AD A6 DF BC B3 BA BE B1 DF BE B1 BB DF  |.very clean and |  8D 56 45 52 59 20 43 4C 45 41 4E 20 41 4E 44 20
00002B90  AB B7 BA DF B9 B3 B0 B0 AD AC DF BE AD BA DF B2  |the floors are m|  54 48 45 20 46 4C 4F 4F 52 53 20 41 52 45 20 4D
00002BA0  BE BB BA DF B0 B9 DF BE 72 A9 BA AD A6 DF AC B2  |ade of a.very sm|  41 44 45 20 4F 46 20 41 8D 56 45 52 59 20 53 4D
00002BB0  B0 B0 AB B7 D3 DF AA B1 B4 B1 B0 A8 B1 DF B2 BE  |ooth, unknown ma|  4F 4F 54 48 2C 20 55 4E 4B 4E 4F 57 4E 20 4D 41
00002BC0  AB BA AD B6 BE B3 D1 DF 2B B7 B6 AC 72 AF BE AD  |terial. This.par|  54 45 52 49 41 4C 2E 20 D4 48 49 53 8D 50 41 52
00002BD0  AB B6 BC AA B3 BE AD DF AD B0 B0 B2 DF AC BA BA  |ticular room see|  54 49 43 55 4C 41 52 20 52 4F 4F 4D 20 53 45 45
00002BE0  B2 AC DF AB B0 DF BD BA DF BE DF AC AA AF AF B3  |ms to be a suppl|  4D 53 20 54 4F 20 42 45 20 41 20 53 55 50 50 4C
00002BF0  A6 72 AD B0 B0 B2 DF A8 B6 AB B7 DF BD B0 B0 AB  |y.room with boot|  59 8D 52 4F 4F 4D 20 57 49 54 48 20 42 4F 4F 54
00002C00  AC D3 DF BE B6 AD DF AB BE B1 B4 AC D3 DF AB AA  |s, air tanks, tu|  53 2C 20 41 49 52 20 54 41 4E 4B 53 2C 20 54 55
00002C10  BD B6 B1 B8 D3 DF BA AB BC D1 2B B7 BA DF B0 B1  |bing, etc.The on|  42 49 4E 47 2C 20 45 54 43 2E D4 48 45 20 4F 4E
00002C20  B3 A6 DF BA A7 B6 AB DF B6 AC DF BB B0 A8 B1 D1  |ly exit is down.|  4C 59 20 45 58 49 54 20 49 53 20 44 4F 57 4E 2E
00002C30  FF 2B B7 B6 AC DF AD B0 B0 B2 DF BE AF AF BA BE  |.This room appea|  00 D4 48 49 53 20 52 4F 4F 4D 20 41 50 50 45 41
00002C40  AD AC DF AB B0 DF BD BA DF AC B0 B2 BA DF B4 B6  |rs to be some ki|  52 53 20 54 4F 20 42 45 20 53 4F 4D 45 20 4B 49
00002C50  B1 BB DF B0 B9 DF BE 72 BC B0 B1 AB AD B0 B3 DF  |nd of a.control |  4E 44 20 4F 46 20 41 8D 43 4F 4E 54 52 4F 4C 20
00002C60  AD B0 B0 B2 D1 DF 30 B1 DF B0 B1 BA DF A8 BE B3  |room. On one wal|  52 4F 4F 4D 2E 20 CF 4E 20 4F 4E 45 20 57 41 4C
00002C70  B3 D3 DF AB B7 BA AD BA DF B6 AC DF BE 72 AF BE  |l, there is a.pa|  4C 2C 20 54 48 45 52 45 20 49 53 20 41 8D 50 41
00002C80  B1 BA B3 DF A8 B6 AB B7 DF BE DF AD B0 AA B1 BB  |nel with a round|  4E 45 4C 20 57 49 54 48 20 41 20 52 4F 55 4E 44
00002C90  DF BD AA AB AB B0 B1 D3 DF BE DF AC B2 BE B3 B3  | button, a small|  20 42 55 54 54 4F 4E 2C 20 41 20 53 4D 41 4C 4C
00002CA0  72 AC AE AA BE AD BA DF BC BE A9 B6 AB A6 DF BE  |.square cavity a|  8D 53 51 55 41 52 45 20 43 41 56 49 54 59 20 41
00002CB0  B1 BB DF BE DF AC B2 BE B3 B3 DF B8 B3 BE AC AC  |nd a small glass|  4E 44 20 41 20 53 4D 41 4C 4C 20 47 4C 41 53 53
00002CC0  DF BD BA BE BB D1 72 2B B7 BA DF AC AE AA BE AD  | bead..The squar|  20 42 45 41 44 2E 8D D4 48 45 20 53 51 55 41 52
00002CD0  BA DF BC BE A9 B6 AB A6 DF B6 AC DF AC BA AB DF  |e cavity is set |  45 20 43 41 56 49 54 59 20 49 53 20 53 45 54 20
00002CE0  B6 B1 DF BE DF AC B3 B0 AB DF BE B1 BB 72 A8 B0  |in a slot and.wo|  49 4E 20 41 20 53 4C 4F 54 20 41 4E 44 8D 57 4F
00002CF0  AA B3 BB DF AF AD B0 BD BE BD B3 A6 DF B2 B0 A9  |uld probably mov|  55 4C 44 20 50 52 4F 42 41 42 4C 59 20 4D 4F 56
00002D00  BA DF B6 B9 DF B6 AB DF B7 BE BB DF BE DF B7 BE  |e if it had a ha|  45 20 49 46 20 49 54 20 48 41 44 20 41 20 48 41
00002D10  B1 BB B3 BA D1 72 2B B7 BA DF B0 B1 B3 A6 DF BA  |ndle..The only e|  4E 44 4C 45 2E 8D D4 48 45 20 4F 4E 4C 59 20 45
00002D20  A7 B6 AB DF B6 AC DF B1 B0 AD AB B7 D1 FF 2B B7  |xit is north..Th|  58 49 54 20 49 53 20 4E 4F 52 54 48 2E 00 D4 48
00002D30  B6 AC DF AD BE AB B7 BA AD DF B3 BE AD B8 BA DF  |is rather large |  49 53 20 52 41 54 48 45 52 20 4C 41 52 47 45 20
00002D40  AD B0 B0 B2 DF BC B0 B1 AB BE B6 B1 AC DF B9 B0  |room contains fo|  52 4F 4F 4D 20 43 4F 4E 54 41 49 4E 53 20 46 4F
00002D50  AA AD 72 B3 BE AD B8 BA DF B2 BE BC B7 B6 B1 BA  |ur.large machine|  55 52 8D 4C 41 52 47 45 20 4D 41 43 48 49 4E 45
00002D60  AC DF B0 B1 DF AC BA AB DF B6 B1 AB B0 DF BA BE  |s on set into ea|  53 20 4F 4E 20 53 45 54 20 49 4E 54 4F 20 45 41
00002D70  BC B7 DF BC B0 AD B1 BA AD D1 72 3A BE BC B7 DF  |ch corner..Each |  43 48 20 43 4F 52 4E 45 52 2E 8D C5 41 43 48 20
00002D80  B2 BE BC B7 B6 B1 BA DF B7 BE AC DF BE DF B3 BE  |machine has a la|  4D 41 43 48 49 4E 45 20 48 41 53 20 41 20 4C 41
00002D90  BD BA B3 DF A8 AD B6 AB AB BA B1 DF B6 B1 DF BE  |bel written in a|  42 45 4C 20 57 52 49 54 54 45 4E 20 49 4E 20 41
00002DA0  B1 72 BE B1 BC B6 BA B1 AB DF 3E A5 AB BA BC DF  |n.ancient Aztec |  4E 8D 41 4E 43 49 45 4E 54 20 C1 5A 54 45 43 20
00002DB0  BB B6 BE B3 BA BC AB D1 72 72 26 B0 AA DF B7 BE  |dialect...You ha|  44 49 41 4C 45 43 54 2E 8D 8D D9 4F 55 20 48 41
00002DC0  A9 BA DF B1 B0 AB B6 BC BA BB DF BE DF B9 BE B6  |ve noticed a fai|  56 45 20 4E 4F 54 49 43 45 44 20 41 20 46 41 49
00002DD0  B1 AB DF B7 AA B2 B2 B6 B1 B8 DF B6 B1 DF AB B7  |nt humming in th|  4E 54 20 48 55 4D 4D 49 4E 47 20 49 4E 20 54 48
00002DE0  BA 72 BD BE BC B4 B8 AD B0 AA B1 BB DF AC B6 B1  |e.background sin|  45 8D 42 41 43 4B 47 52 4F 55 4E 44 20 53 49 4E
00002DF0  BC BA DF A6 B0 AA DF BA B1 AB BA AD BA BB DF AB  |ce you entered t|  43 45 20 59 4F 55 20 45 4E 54 45 52 45 44 20 54
00002E00  B7 B6 AC DF BE AD BA BE D1 72 2B B7 BA AD BA DF  |his area..There |  48 49 53 20 41 52 45 41 2E 8D D4 48 45 52 45 20
00002E10  BE AD BA DF BA A7 B6 AB AC DF AB B0 DF AB B7 BA  |are exits to the|  41 52 45 20 45 58 49 54 53 20 54 4F 20 54 48 45
00002E20  DF A8 BA AC AB D3 DF BA BE AC AB DF BE B1 BB 72  | west, east and.|  20 57 45 53 54 2C 20 45 41 53 54 20 41 4E 44 8D
00002E30  AC B0 AA AB B7 D1 FF 2B B7 B6 AC DF AC BA BA B2  |south..This seem|  53 4F 55 54 48 2E 00 D4 48 49 53 20 53 45 45 4D
00002E40  AC DF AB B0 DF BD BA DF AB B7 BA DF B2 BE B6 B1  |s to be the main|  53 20 54 4F 20 42 45 20 54 48 45 20 4D 41 49 4E
00002E50  AB BA B1 BE B1 BC BA DF AD B0 B0 B2 72 B9 B0 AD  |tenance room.for|  54 45 4E 41 4E 43 45 20 52 4F 4F 4D 8D 46 4F 52
00002E60  DF AB B7 BA DF B9 B0 AA AD DF B2 BE BC B7 B6 B1  | the four machin|  20 54 48 45 20 46 4F 55 52 20 4D 41 43 48 49 4E
00002E70  BA AC DF B6 B1 DF AB B7 BA DF B0 AB B7 BA AD DF  |es in the other |  45 53 20 49 4E 20 54 48 45 20 4F 54 48 45 52 20
00002E80  AD B0 B0 B2 D1 2B B7 BA DF B0 B1 B3 A6 DF BA A7  |room.The only ex|  52 4F 4F 4D 2E D4 48 45 20 4F 4E 4C 59 20 45 58
00002E90  B6 AB DF B6 AC DF AB B0 DF AB B7 BA DF B1 B0 AD  |it is to the nor|  49 54 20 49 53 20 54 4F 20 54 48 45 20 4E 4F 52
00002EA0  AB B7 D1 FF 2B B7 B6 AC DF AD B0 B0 B2 DF B6 AC  |th..This room is|  54 48 2E 00 D4 48 49 53 20 52 4F 4F 4D 20 49 53
00002EB0  DF AC B0 DF BD B0 AD B6 B1 B8 DF AB B7 BE AB DF  | so boring that |  20 53 4F 20 42 4F 52 49 4E 47 20 54 48 41 54 20
00002EC0  B6 AB DF B7 BE AC DF B1 B0 72 BB BA AC BC AD B6  |it has no.descri|  49 54 20 48 41 53 20 4E 4F 8D 44 45 53 43 52 49
00002ED0  AF AB B6 B0 B1 D1 FF FF FF FF FF FF FF FF FF FF  |ption...........|  50 54 49 4F 4E 2E 00 00 00 00 00 00 00 00 00 00
00002EE0  FF FF FF FF FF 2B B7 B6 AC DF AD B0 B0 B2 DF B3  |.....This room l|  00 00 00 00 00 D4 48 49 53 20 52 4F 4F 4D 20 4C
00002EF0  B0 B0 B4 AC DF B3 B6 B4 BA DF AB B7 BA DF B0 AB  |ooks like the ot|  4F 4F 4B 53 20 4C 49 4B 45 20 54 48 45 20 4F 54
00002F00  B7 BA AD AC DF B6 B1 DF AB B7 BA 72 B2 BE A5 BA  |hers in the.maze|  48 45 52 53 20 49 4E 20 54 48 45 8D 4D 41 5A 45
00002F10  DF BA A7 BC BA AF AB DF AB B7 BE AB DF B6 B1 DF  | except that in |  20 45 58 43 45 50 54 20 54 48 41 54 20 49 4E 20
00002F20  B6 AB AC DF BC BA B1 AB BA AD D3 DF AB B7 BA AD  |its center, ther|  49 54 53 20 43 45 4E 54 45 52 2C 20 54 48 45 52
00002F30  BA 72 B6 AC DF BE DF BC B0 B3 AA B2 B1 DF BE BD  |e.is a column ab|  45 8D 49 53 20 41 20 43 4F 4C 55 4D 4E 20 41 42
00002F40  B0 AA AB DF B0 B1 BA DF B2 BA AB BA AD DF B7 B6  |out one meter hi|  4F 55 54 20 4F 4E 45 20 4D 45 54 45 52 20 48 49
00002F50  B8 B7 D1 DF DF 2B B7 BA AD BA B6 AC DF BE DF AC  |gh.  Thereis a s|  47 48 2E 20 20 D4 48 45 52 45 49 53 20 41 20 53
00002F60  A8 BA BA AB D3 DF B7 BA BE A9 A6 D3 DF B7 AA B2  |weet, heavy, hum|  57 45 45 54 2C 20 48 45 41 56 59 2C 20 48 55 4D
00002F70  B6 BB DF B0 BB B0 AA AD DF BC B0 B2 B6 B1 B8 72  |id odour coming.|  49 44 20 4F 44 4F 55 52 20 43 4F 4D 49 4E 47 8D
00002F80  B9 AD B0 B2 DF AB B7 BA DF B1 B0 AD AB B7 A8 BA  |from the northwe|  46 52 4F 4D 20 54 48 45 20 4E 4F 52 54 48 57 45
00002F90  AC AB DF BE B1 BB DF BE B1 B0 AB B7 BA AD DF AF  |st and another p|  53 54 20 41 4E 44 20 41 4E 4F 54 48 45 52 20 50
00002FA0  BE AB B7 72 BE AC BC BA B1 BB AC D1 FF 30 B1 BA  |ath.ascends..One|  41 54 48 8D 41 53 43 45 4E 44 53 2E 00 CF 4E 45
00002FB0  DF A8 B7 B0 B3 BA DF A8 BE B3 B3 DF B0 B9 DF AB  | whole wall of t|  20 57 48 4F 4C 45 20 57 41 4C 4C 20 4F 46 20 54
00002FC0  B7 B6 AC DF AD B0 B0 B2 DF B7 BE AC DF BE DF B2  |his room has a m|  48 49 53 20 52 4F 4F 4D 20 48 41 53 20 41 20 4D
00002FD0  BE AF DF B0 B9 AB B7 BA DF 3A BE AD AB B7 DF B0  |ap ofthe Earth o|  41 50 20 4F 46 54 48 45 20 C5 41 52 54 48 20 4F
00002FE0  B1 DF B6 AB D1 DF 2B B7 BA AD BA DF B6 AC DF BA  |n it. There is e|  4E 20 49 54 2E 20 D4 48 45 52 45 20 49 53 20 45
00002FF0  B1 B0 AA B8 B7 AB DF B3 B6 B8 B7 AB 72 B9 AD B0  |nought light.fro|  4E 4F 55 47 48 54 20 4C 49 47 48 54 8D 46 52 4F
00003000  B2 DF AB B7 B6 AC DF B2 BE AF DF AB B0 DF B3 B6  |m this map to li|  4D 20 54 48 49 53 20 4D 41 50 20 54 4F 20 4C 49
00003010  B8 B7 AB DF AA AF DF AB B7 BA DF AD B0 B0 B2 D1  |ght up the room.|  47 48 54 20 55 50 20 54 48 45 20 52 4F 4F 4D 2E
00003020  72 2B B7 BA AD BA DF B6 AC DF BE DF B3 BE AD B8  |.There is a larg|  8D D4 48 45 52 45 20 49 53 20 41 20 4C 41 52 47
00003030  BA DF B1 AA B2 BD BA AD DF B0 B9 DF AC B2 BE B3  |e number of smal|  45 20 4E 55 4D 42 45 52 20 4F 46 20 53 4D 41 4C
00003040  B3 DF AD BA BB 72 B3 B6 B8 B7 AB AC DF B8 B3 B0  |l red.lights glo|  4C 20 52 45 44 8D 4C 49 47 48 54 53 20 47 4C 4F
00003050  A8 B6 B1 B8 DF B6 B1 DF A9 BE AD B6 B0 AA AC DF  |wing in various |  57 49 4E 47 20 49 4E 20 56 41 52 49 4F 55 53 20
00003060  BC B0 AA B1 AB AD B6 BA AC DF B0 B1 72 AB B7 BA  |countries on.the|  43 4F 55 4E 54 52 49 45 53 20 4F 4E 8D 54 48 45
00003070  DF B2 BE AF DE DF 2B B7 BA AD BA DF BE AD BA DF  | map! There are |  20 4D 41 50 21 20 D4 48 45 52 45 20 41 52 45 20
00003080  BE BD B0 AA AB DF B7 BE B3 B9 DF BE AC DF B2 BE  |about half as ma|  41 42 4F 55 54 20 48 41 4C 46 20 41 53 20 4D 41
00003090  B1 A6 72 A6 BA B3 B3 B0 A8 DF B3 B6 B8 B7 AB AC  |ny.yellow lights|  4E 59 8D 59 45 4C 4C 4F 57 20 4C 49 47 48 54 53
000030A0  DF BE AC DF AD BA BB DF B0 B1 BA AC DF BE B1 BB  | as red ones and|  20 41 53 20 52 45 44 20 4F 4E 45 53 20 41 4E 44
000030B0  DF B0 B1 B3 A6 DF BE 72 B9 BA A8 DF B8 AD BA BA  | only a.few gree|  20 4F 4E 4C 59 20 41 8D 46 45 57 20 47 52 45 45
000030C0  B1 DF B0 B1 BA AC D1 72 72 26 B0 AA DF B1 B0 AB  |n ones...You not|  4E 20 4F 4E 45 53 2E 8D 8D D9 4F 55 20 4E 4F 54
000030D0  B6 BC BA DF AB B7 BE AB DF AB B7 BA AD BA DF BE  |ice that there a|  49 43 45 20 54 48 41 54 20 54 48 45 52 45 20 41
000030E0  AD BA DF BE DF B3 B0 AB DF B0 B9 DF AD BA BB 72  |re a lot of red.|  52 45 20 41 20 4C 4F 54 20 4F 46 20 52 45 44 8D
000030F0  B3 B6 B8 B7 AB AC DF B6 B1 DF 3A AA AD B0 AF BA  |lights in Europe|  4C 49 47 48 54 53 20 49 4E 20 C5 55 52 4F 50 45
00003100  D3 DF 3C BE B1 BE BB BE DF BE B1 BB DF AB B7 BA  |, Canada and the|  2C 20 C3 41 4E 41 44 41 20 41 4E 44 20 54 48 45
00003110  DF 2A B1 B6 AB BA BB 72 2C AB BE AB BA AC DF BD  | United.States b|  20 D5 4E 49 54 45 44 8D D3 54 41 54 45 53 20 42
00003120  AA AB DF B0 B1 B3 A6 DF BE DF B9 BA A8 DF B6 B1  |ut only a few in|  55 54 20 4F 4E 4C 59 20 41 20 46 45 57 20 49 4E
00003130  DF 3E B9 AD B6 BC BE DF BE B1 BB 72 33 BE AB B6  | Africa and.Lati|  20 C1 46 52 49 43 41 20 41 4E 44 8D CC 41 54 49
00003140  B1 DF 3E B2 BA AD B6 BC BE DE 72 72 2B B7 BA AD  |n America!..Ther|  4E 20 C1 4D 45 52 49 43 41 21 8D 8D D4 48 45 52
00003150  BA DF BE AD BA DF BA A7 B6 AB AC DF AB B0 DF AB  |e are exits to t|  45 20 41 52 45 20 45 58 49 54 53 20 54 4F 20 54
00003160  B7 BA DF AC B0 AA AB B7 BA BE AC AB D3 DF AC B0  |he southeast, so|  48 45 20 53 4F 55 54 48 45 41 53 54 2C 20 53 4F
00003170  AA AB B7 72 BE B1 BB DF B1 B0 AD AB B7 D1 FF 2B  |uth.and north..T|  55 54 48 8D 41 4E 44 20 4E 4F 52 54 48 2E 00 D4
00003180  B7 B6 AC DF AC BA BA B2 AC DF AB B0 DF BD BA DF  |his seems to be |  48 49 53 20 53 45 45 4D 53 20 54 4F 20 42 45 20
00003190  BE DF BD AD B6 BA B9 B6 B1 B8 DF AD B0 B0 B2 D1  |a briefing room.|  41 20 42 52 49 45 46 49 4E 47 20 52 4F 4F 4D 2E
000031A0  DF DF 2B B7 BA AD BA B6 AC DF BE DF B3 BE AD B8  |  Thereis a larg|  20 20 D4 48 45 52 45 49 53 20 41 20 4C 41 52 47
000031B0  BA DF AB BE BD B3 BA DF B6 B1 DF AB B7 BA DF BC  |e table in the c|  45 20 54 41 42 4C 45 20 49 4E 20 54 48 45 20 43
000031C0  BA B1 AB BA AD DF B0 B1 DF AB B7 BA 72 AD B0 B0  |enter on the.roo|  45 4E 54 45 52 20 4F 4E 20 54 48 45 8D 52 4F 4F
000031D0  B2 DF BE B1 BB DF AC BA A9 BA B1 DF BC B7 BE B6  |m and seven chai|  4D 20 41 4E 44 20 53 45 56 45 4E 20 43 48 41 49
000031E0  AD AC DF BE AD B0 AA B1 BB DF B6 AB D1 DF DF 3E  |rs around it.  A|  52 53 20 41 52 4F 55 4E 44 20 49 54 2E 20 20 C1
000031F0  AB DF B0 B1 BA BA B1 BB DF B0 B9 DF AB B7 BA DF  |t oneend of the |  54 20 4F 4E 45 45 4E 44 20 4F 46 20 54 48 45 20
00003200  AD B0 B0 B2 D3 DF AB B7 BA AD BA DF B6 AC DF A8  |room, there is w|  52 4F 4F 4D 2C 20 54 48 45 52 45 20 49 53 20 57
00003210  B7 BE AB DF B3 B0 B0 B4 AC 72 B3 B6 B4 BA DF BE  |hat looks.like a|  48 41 54 20 4C 4F 4F 4B 53 8D 4C 49 4B 45 20 41
00003220  DF A9 B6 BA A8 B6 B1 B8 DF AC BC AD BA BA B1 D1  | viewing screen.|  20 56 49 45 57 49 4E 47 20 53 43 52 45 45 4E 2E
00003230  DF 30 B1 DF AB B7 BA DF AB BE BD B3 BA D3 72 AB  | On the table,.t|  20 CF 4E 20 54 48 45 20 54 41 42 4C 45 2C 8D 54
00003240  B7 BA AD BA DF B6 AC DF BE DF BC B0 B1 AC B0 B3  |here is a consol|  48 45 52 45 20 49 53 20 41 20 43 4F 4E 53 4F 4C
00003250  BA DF A8 B6 AB B7 DF BE DF BB B6 BE B3 DF AB B7  |e with a dial th|  45 20 57 49 54 48 20 41 20 44 49 41 4C 20 54 48
00003260  BE AB DF B7 BE AC 72 B9 B0 AA AD DF AF B0 AC AC  |at has.four poss|  41 54 20 48 41 53 8D 46 4F 55 52 20 50 4F 53 53
00003270  B6 BD B3 BA DF AF AD BA AC BA AB AC D1 DF 3A A7  |ible presets. Ex|  49 42 4C 45 20 50 52 45 53 45 54 53 2E 20 C5 58
00003280  B6 AB AC DF BE AD BA DF AB B0 DF AB B7 BA 72 B1  |its are to the.n|  49 54 53 20 41 52 45 20 54 4F 20 54 48 45 8D 4E
00003290  B0 AD AB B7 BA BE AC AB DF BE B1 BB DF AC B0 AA  |ortheast and sou|  4F 52 54 48 45 41 53 54 20 41 4E 44 20 53 4F 55
000032A0  AB B7 D1 FF 2B B7 B6 AC DF B0 A9 BE B3 DF AD B0  |th..This oval ro|  54 48 2E 00 D4 48 49 53 20 4F 56 41 4C 20 52 4F
000032B0  B0 B2 DF B7 BE AC DF BE DF B3 BE AD B8 BA DF B0  |om has a large o|  4F 4D 20 48 41 53 20 41 20 4C 41 52 47 45 20 4F
000032C0  A9 BE B3 DF AB BE BD B3 BA 72 BE AB DF B6 AB AC  |val table.at its|  56 41 4C 20 54 41 42 4C 45 8D 41 54 20 49 54 53
000032D0  DF BC BA B1 AB BA AD D1 DF 2B B7 BA AD BA DF BE  | center. There a|  20 43 45 4E 54 45 52 2E 20 D4 48 45 52 45 20 41
000032E0  AD BA DF AE AA B6 AB BA DF BE DF B9 BA A8 72 B0  |re quite a few.o|  52 45 20 51 55 49 54 45 20 41 20 46 45 57 8D 4F
000032F0  BD B5 BA BC AB AC DF AC AA AC AF BA B1 BB BA BB  |bjects suspended|  42 4A 45 43 54 53 20 53 55 53 50 45 4E 44 45 44
00003300  DF B6 B1 DF B2 B6 BB D2 BE B6 AD DF D7 AA B1 BE  | in mid-air (una|  20 49 4E 20 4D 49 44 2D 41 49 52 20 28 55 4E 41
00003310  B6 BB BA BB DE D6 72 A8 B7 B6 BC B7 DF AF B0 B6  |ided!).which poi|  49 44 45 44 21 29 8D 57 48 49 43 48 20 50 4F 49
00003320  B1 AB DF BE AB DF AB B7 BA DF AC AF BE BC BA DF  |nt at the space |  4E 54 20 41 54 20 54 48 45 20 53 50 41 43 45 20
00003330  B5 AA AC AB DF BE BD B0 A9 BA DF AB B7 BA 72 AB  |just above the.t|  4A 55 53 54 20 41 42 4F 56 45 20 54 48 45 8D 54
00003340  BE BD B3 BA D1 DF 30 B1 DF AB B7 BA DF AC B6 BB  |able. On the sid|  41 42 4C 45 2E 20 CF 4E 20 54 48 45 20 53 49 44
00003350  BA DF B0 B9 DF AB B7 BA DF B0 BD B5 BA BC AB DF  |e of the object |  45 20 4F 46 20 54 48 45 20 4F 42 4A 45 43 54 20
00003360  AB B7 BE AB 72 B6 AC DF B9 BE BC B6 B1 B8 DF AB  |that.is facing t|  54 48 41 54 8D 49 53 20 46 41 43 49 4E 47 20 54
00003370  B7 BA DF AB BE BD B3 BA D3 DF AB B7 BA AD BA DF  |he table, there |  48 45 20 54 41 42 4C 45 2C 20 54 48 45 52 45 20
00003380  B6 AC DF BE DF BB B0 B2 BA 72 AC B7 BE AF BA BB  |is a dome.shaped|  49 53 20 41 20 44 4F 4D 45 8D 53 48 41 50 45 44
00003390  DF AF AD B0 AB AD AA AC B6 B0 B1 D1 DF 2B B7 BA  | protrusion. The|  20 50 52 4F 54 52 55 53 49 4F 4E 2E 20 D4 48 45
000033A0  DF B0 B1 B3 A6 DF BA A7 B6 AB DF B6 AC DF AB B0  | only exit is to|  20 4F 4E 4C 59 20 45 58 49 54 20 49 53 20 54 4F
000033B0  72 AB B7 BA DF B1 B0 AD AB B7 D1 FF 2B B7 BA AC  |.the north..Thes|  8D 54 48 45 20 4E 4F 52 54 48 2E 00 D4 48 45 53
000033C0  BA DF BA A7 AB AD BE D2 AB BA AD AD BA AC AB AD  |e extra-terrestr|  45 20 45 58 54 52 41 2D 54 45 52 52 45 53 54 52
000033D0  B6 BE B3 AC DF A8 BA AD BA DF BB BA B9 B6 B1 B6  |ials were defini|  49 41 4C 53 20 57 45 52 45 20 44 45 46 49 4E 49
000033E0  AB BA B3 A6 B1 B0 AB DF A9 BA AD A6 DF B9 AA AC  |telynot very fus|  54 45 4C 59 4E 4F 54 20 56 45 52 59 20 46 55 53
000033F0  AC A6 DF BE BD B0 AA AB DF AB B7 BA B6 AD DF AF  |sy about their p|  53 59 20 41 42 4F 55 54 20 54 48 45 49 52 20 50
00003400  AD B6 A9 BE BC A6 DF B9 B0 AD 72 AB B7 B6 AC DF  |rivacy for.this |  52 49 56 41 43 59 20 46 4F 52 8D 54 48 49 53 20
00003410  AD B0 B0 B2 DF BC B0 B1 AB BE B6 B1 AC DF AB A8  |room contains tw|  52 4F 4F 4D 20 43 4F 4E 54 41 49 4E 53 20 54 57
00003420  B0 DF AD B0 A8 AC DF B0 B9 DF BD BA BB AC D1 DF  |o rows of beds. |  4F 20 52 4F 57 53 20 4F 46 20 42 45 44 53 2E 20
00003430  DF 36 AB B6 AC DF B0 BD A9 B6 B0 AA AC DF BD A6  | Itis obvious by|  20 C9 54 49 53 20 4F 42 56 49 4F 55 53 20 42 59
00003440  DF AB B7 BA DF AC B6 A5 BA DF B0 B9 DF AB B7 BA  | the size of the|  20 54 48 45 20 53 49 5A 45 20 4F 46 20 54 48 45
00003450  DF BD BA BB AC DF AB B7 BE AB 72 AB B7 BA B6 AD  | beds that.their|  20 42 45 44 53 20 54 48 41 54 8D 54 48 45 49 52
00003460  DF AA AC BA AD AC DF BE AD BA DF AC B3 B6 B8 B7  | users are sligh|  20 55 53 45 52 53 20 41 52 45 20 53 4C 49 47 48
00003470  AB B3 A6 DF B3 BE AD B8 BA AD DF AB B7 BE B1 72  |tly larger than.|  54 4C 59 20 4C 41 52 47 45 52 20 54 48 41 4E 8D
00003480  B7 AA B2 BE B1 AC D1 DF 2B B7 BA AD BA DF BE AD  |humans. There ar|  48 55 4D 41 4E 53 2E 20 D4 48 45 52 45 20 41 52
00003490  BA DF BA A7 B6 AB AC DF AB B0 DF AB B7 BA DF AC  |e exits to the s|  45 20 45 58 49 54 53 20 54 4F 20 54 48 45 20 53
000034A0  B0 AA AB B7 D3 72 B1 B0 AD AB B7 A8 BA AC AB DF  |outh,.northwest |  4F 55 54 48 2C 8D 4E 4F 52 54 48 57 45 53 54 20
000034B0  BE B1 BB DF AC B0 AA AB B7 A8 BA AC AB D1 FF 3E  |and southwest..A|  41 4E 44 20 53 4F 55 54 48 57 45 53 54 2E 00 C1
000034C0  AC DF A6 B0 AA DF BA B1 AB BA AD DF AB B7 B6 AC  |s you enter this|  53 20 59 4F 55 20 45 4E 54 45 52 20 54 48 49 53
000034D0  DF AD B0 B0 B2 D3 DF A6 B0 AA DF BE AD BA DF B9  | room, you are f|  20 52 4F 4F 4D 2C 20 59 4F 55 20 41 52 45 20 46
000034E0  B6 B3 B3 BA BB 72 A8 B6 AB B7 DF BE DF AD BA B9  |illed.with a ref|  49 4C 4C 45 44 8D 57 49 54 48 20 41 20 52 45 46
000034F0  AD BA AC B7 B6 B1 B8 DF AC BA B1 AC BA DF B0 B9  |reshing sense of|  52 45 53 48 49 4E 47 20 53 45 4E 53 45 20 4F 46
00003500  DF B9 BE B2 B6 B3 B6 BE AD B6 AB A6 DE 72 2B B7  | familiarity!.Th|  20 46 41 4D 49 4C 49 41 52 49 54 59 21 8D D4 48
00003510  B6 AC DF AD B0 B0 B2 DF B3 B0 B0 B4 AC DF B3 B6  |is room looks li|  49 53 20 52 4F 4F 4D 20 4C 4F 4F 4B 53 20 4C 49
00003520  B4 BA DF BE DF B7 AA B8 BA DF B8 BE AD BB BA B1  |ke a huge garden|  4B 45 20 41 20 48 55 47 45 20 47 41 52 44 45 4E
00003530  D1 72 3E BC AB AA BE B3 B3 A6 D3 DF B6 AB DF AD  |..Actually, it r|  2E 8D C1 43 54 55 41 4C 4C 59 2C 20 49 54 20 52
00003540  BA AC BA B2 BD B3 BA AC DF BE DF B8 AD BA BA B1  |esembles a green|  45 53 45 4D 42 4C 45 53 20 41 20 47 52 45 45 4E
00003550  B7 B0 AA AC BA DF B2 B0 AD BA AB B7 BE B1 DF B6  |house morethan i|  48 4F 55 53 45 20 4D 4F 52 45 54 48 41 4E 20 49
00003560  AB DF AD BA AC BA B2 BD B3 BA AC DF BE DF B8 BE  |t resembles a ga|  54 20 52 45 53 45 4D 42 4C 45 53 20 41 20 47 41
00003570  AD BB BA B1 DF A8 B6 AB B7 72 BA A7 AB AD BA B2  |rden with.extrem|  52 44 45 4E 20 57 49 54 48 8D 45 58 54 52 45 4D
00003580  BA B3 A6 DF BD AD B6 B8 B7 AB DF B3 B6 B8 B7 AB  |ely bright light|  45 4C 59 20 42 52 49 47 48 54 20 4C 49 47 48 54
00003590  AC DF AC B7 B6 B1 B6 B1 B8 DF BB B0 A8 B1 DF B0  |s shining down o|  53 20 53 48 49 4E 49 4E 47 20 44 4F 57 4E 20 4F
000035A0  B1 72 A9 BE AD B6 B0 AA AC DF AF B3 BE B1 AB AC  |n.various plants|  4E 8D 56 41 52 49 4F 55 53 20 50 4C 41 4E 54 53
000035B0  D1 DF 3E DF B3 BE AD B8 BA DF AF BE AB B7 A8 BE  |. A large pathwa|  2E 20 C1 20 4C 41 52 47 45 20 50 41 54 48 57 41
000035C0  A6 DF B3 BA BE BB AC 72 AB B0 DF AB B7 BA DF B1  |y leads.to the n|  59 20 4C 45 41 44 53 8D 54 4F 20 54 48 45 20 4E
000035D0  B0 AD AB B7 BA BE AC AB DF BE B1 BB DF BE DF B1  |ortheast and a n|  4F 52 54 48 45 41 53 54 20 41 4E 44 20 41 20 4E
000035E0  BE AD AD B0 A8 DF BC B0 AD AD B6 BB B0 AD 72 BA  |arrow corridor.e|  41 52 52 4F 57 20 43 4F 52 52 49 44 4F 52 8D 45
000035F0  A7 B6 AB AC DF AB B0 DF AB B7 BA DF AC B0 AA AB  |xits to the sout|  58 49 54 53 20 54 4F 20 54 48 45 20 53 4F 55 54
00003600  B7 BA BE AC AB D1 DF 2B B7 BA DF B2 B0 AC AB 72  |heast. The most.|  48 45 41 53 54 2E 20 D4 48 45 20 4D 4F 53 54 8D
00003610  AF AD BA BB B0 B2 B6 B1 BE B1 AB DF AF B3 BE B1  |predominant plan|  50 52 45 44 4F 4D 49 4E 41 4E 54 20 50 4C 41 4E
00003620  AB DF B6 B1 DF AB B7 BA DF B8 BE AD BB BA B1 DF  |t in the garden |  54 20 49 4E 20 54 48 45 20 47 41 52 44 45 4E 20
00003630  B6 AC DF AB B7 BA 72 3E B2 BE AD BE B1 AB B7 D1  |is the.Amaranth.|  49 53 20 54 48 45 8D C1 4D 41 52 41 4E 54 48 2E
00003640  72 72 2B B7 BA AD BA DF BE AD BA DF BE DF B1 AA  |..There are a nu|  8D 8D D4 48 45 52 45 20 41 52 45 20 41 20 4E 55
00003650  B2 BD BA AD DF B0 B9 DF BB AA BC AB AC DF B3 BA  |mber of ducts le|  4D 42 45 52 20 4F 46 20 44 55 43 54 53 20 4C 45
00003660  BE BB B6 B1 B8 DF B0 AA AB 72 B0 B9 DF AB B7 BA  |ading out.of the|  41 44 49 4E 47 20 4F 55 54 8D 4F 46 20 54 48 45
00003670  DF B1 B0 AD AB B7 DF BA B1 BB DF B0 B9 DF AB B7  | north end of th|  20 4E 4F 52 54 48 20 45 4E 44 20 4F 46 20 54 48
00003680  B6 AC DF AD B0 B0 B2 DF BE B1 BB DF BE B1 72 BA  |is room and an.e|  49 53 20 52 4F 4F 4D 20 41 4E 44 20 41 4E 8D 45
00003690  AE AA BE B3 DF B1 AA B2 BD BA AD DF B3 BA BE BB  |qual number lead|  51 55 41 4C 20 4E 55 4D 42 45 52 20 4C 45 41 44
000036A0  B6 B1 B8 DF B6 B1 AB B0 DF AB B7 BA DF AD B0 B0  |ing into the roo|  49 4E 47 20 49 4E 54 4F 20 54 48 45 20 52 4F 4F
000036B0  B2 DF B9 AD B0 B2 72 AB B7 BA DF AC B0 AA AB B7  |m from.the south|  4D 20 46 52 4F 4D 8D 54 48 45 20 53 4F 55 54 48
000036C0  D1 DF 2B B7 BA AD BA DF B6 AC DF BE DF AC B0 AA  |. There is a sou|  2E 20 D4 48 45 52 45 20 49 53 20 41 20 53 4F 55
000036D0  AB B7 D0 B1 B0 AD AB B7 72 BD AD BA BA A5 BA DF  |th/north.breeze |  54 48 2F 4E 4F 52 54 48 8D 42 52 45 45 5A 45 20
000036E0  B0 B9 DF B9 AD BA AC B7 D3 DF B0 A7 A6 B8 BA B1  |of fresh, oxygen|  4F 46 20 46 52 45 53 48 2C 20 4F 58 59 47 45 4E
000036F0  BE AB BA BB DF BE B6 AD DF BD B3 B0 A8 B6 B1 B8  |ated air blowing|  41 54 45 44 20 41 49 52 20 42 4C 4F 57 49 4E 47
00003700  72 AB B7 AD B0 AA B8 B7 DF AB B7 BA DF AD B0 B0  |.through the roo|  8D 54 48 52 4F 55 47 48 20 54 48 45 20 52 4F 4F
00003710  B2 D1 DF 3E DF AB B7 B0 AA B8 B7 AB DF B7 B6 AB  |m. A thought hit|  4D 2E 20 C1 20 54 48 4F 55 47 48 54 20 48 49 54
00003720  AC DF A6 B0 AA AD 72 B7 BA BE BB DF B3 B6 B4 BA  |s your.head like|  53 20 59 4F 55 52 8D 48 45 41 44 20 4C 49 4B 45
00003730  DF BE DF AB B0 B1 DF B0 B9 DF BD AD B6 BC B4 AC  | a ton of bricks|  20 41 20 54 4F 4E 20 4F 46 20 42 52 49 43 4B 53
00003740  D3 DF AB B7 B6 AC DF B6 AC DF A8 B7 BA AD BA AB  |, this is wheret|  2C 20 54 48 49 53 20 49 53 20 57 48 45 52 45 54
00003750  B7 BA DF B0 A7 A6 B8 BA B1 DF B6 AC DF B8 BA B1  |he oxygen is gen|  48 45 20 4F 58 59 47 45 4E 20 49 53 20 47 45 4E
00003760  BA AD BE AB BA BB DF B9 B0 AD DF AB B7 B6 AC DF  |erated for this |  45 52 41 54 45 44 20 46 4F 52 20 54 48 49 53 20
00003770  BA B1 AB B6 AD BA 72 AA B1 BB BA AD B8 AD B0 AA  |entire.undergrou|  45 4E 54 49 52 45 8D 55 4E 44 45 52 47 52 4F 55
00003780  B1 BB DF BE AD BA BE DE FF 2B B7 B6 AC DF AD B0  |nd area!.This ro|  4E 44 20 41 52 45 41 21 00 D4 48 49 53 20 52 4F
00003790  B0 B2 DF B6 AC DF B9 AA B3 B3 DF B0 B9 DF B2 B0  |om is full of mo|  4F 4D 20 49 53 20 46 55 4C 4C 20 4F 46 20 4D 4F
000037A0  BD B6 B3 BA DF B2 BE BC B7 B6 B1 BA AD A6 D1 72  |bile machinery..|  42 49 4C 45 20 4D 41 43 48 49 4E 45 52 59 2E 8D
000037B0  2A B1 B9 B0 AD AB AA B1 BE AB BA B3 A6 D3 DF BE  |Unfortunately, a|  D5 4E 46 4F 52 54 55 4E 41 54 45 4C 59 2C 20 41
000037C0  B3 B3 DF B0 B9 DF AB B7 BA DF A9 BA B7 B6 BC B3  |ll of the vehicl|  4C 4C 20 4F 46 20 54 48 45 20 56 45 48 49 43 4C
000037D0  BA AC DF BE AD BA 72 B1 B0 AB DF B6 B1 DF A8 B0  |es are.not in wo|  45 53 20 41 52 45 8D 4E 4F 54 20 49 4E 20 57 4F
000037E0  AD B4 B6 B1 B8 DF B0 AD BB BA AD D1 DF 30 B1 BA  |rking order. One|  52 4B 49 4E 47 20 4F 52 44 45 52 2E 20 CF 4E 45
000037F0  DF B2 BE BC B7 B6 B1 BA D3 DF B6 B1 72 AF BE AD  | machine, in.par|  20 4D 41 43 48 49 4E 45 2C 20 49 4E 8D 50 41 52
00003800  AB B6 BC AA B3 BE AD D3 DF BB AD BE A8 AC DF A6  |ticular, draws y|  54 49 43 55 4C 41 52 2C 20 44 52 41 57 53 20 59
00003810  B0 AA AD DF BE AB AB BA B1 AB B6 B0 B1 D1 DF 36  |our attention. I|  4F 55 52 20 41 54 54 45 4E 54 49 4F 4E 2E 20 C9
00003820  AB 72 AC BA BA B2 AC DF AB B0 DF B7 BE A9 BA DF  |t.seems to have |  54 8D 53 45 45 4D 53 20 54 4F 20 48 41 56 45 20
00003830  A8 B7 BE AB DF B3 B0 B0 B4 AC DF B3 B6 B4 BA DF  |what looks like |  57 48 41 54 20 4C 4F 4F 4B 53 20 4C 49 4B 45 20
00003840  BE DF B3 BE AC BA AD 72 B2 B0 AA B1 AB BA BB DF  |a laser.mounted |  41 20 4C 41 53 45 52 8D 4D 4F 55 4E 54 45 44 20
00003850  B0 B1 DF B6 AB D1 DF 2B B7 B6 AC DF B3 BE AC BA  |on it. This lase|  4F 4E 20 49 54 2E 20 D4 48 49 53 20 4C 41 53 45
00003860  AD DF B2 BE BC B7 B6 B1 BA DF BE B3 AC B0 72 A8  |r machine also.w|  52 20 4D 41 43 48 49 4E 45 20 41 4C 53 4F 8D 57
00003870  B6 B3 B3 DF B1 B0 AB DF AD AA B1 D3 DF AC B6 B1  |ill not run, sin|  49 4C 4C 20 4E 4F 54 20 52 55 4E 2C 20 53 49 4E
00003880  BC BA DF BE DF A9 BA AD A6 DF B7 BA BE A9 A6 DF  |ce a very heavy |  43 45 20 41 20 56 45 52 59 20 48 45 41 56 59 20
00003890  B0 BD B5 BA BC AB 72 BC AD AA AC B7 BA BB DF B6  |object.crushed i|  4F 42 4A 45 43 54 8D 43 52 55 53 48 45 44 20 49
000038A0  AB D1 DF 2B B7 B6 AC DF B6 AC DF AF AD B0 BD BE  |t. This is proba|  54 2E 20 D4 48 49 53 20 49 53 20 50 52 4F 42 41
000038B0  BD B3 A6 DF A8 B7 BE AB DF A8 BE AC 72 AA AC BA  |bly what was.use|  42 4C 59 20 57 48 41 54 20 57 41 53 8D 55 53 45
000038C0  BB DF AB B0 DF B2 BE B4 BA DF AB B7 BA DF BA B1  |d to make the en|  44 20 54 4F 20 4D 41 4B 45 20 54 48 45 20 45 4E
000038D0  AB B6 AD BA DF AA B1 BB BA AD B8 AD B0 AA B1 BB  |tire underground|  54 49 52 45 20 55 4E 44 45 52 47 52 4F 55 4E 44
000038E0  72 BE AD BA BE D1 72 72 2F BE AB B7 A8 BE A6 AC  |.area...Pathways|  8D 41 52 45 41 2E 8D 8D D0 41 54 48 57 41 59 53
000038F0  DF BA A7 B6 AB DF AB B0 DF AB B7 BA DF B1 B0 AD  | exit to the nor|  20 45 58 49 54 20 54 4F 20 54 48 45 20 4E 4F 52
00003900  AB B7 DF BE B1 BB 72 AC B0 AA AB B7 A8 BA AC AB  |th and.southwest|  54 48 20 41 4E 44 8D 53 4F 55 54 48 57 45 53 54
00003910  D1 FF 3E B9 AB BA AD DF BC AA AD A9 B6 B1 B8 DF  |..After curving |  2E 00 C1 46 54 45 52 20 43 55 52 56 49 4E 47 20
00003920  AB A8 B6 BC BA D3 DF AB B7 BA DF AF BE AB B7 A8  |twice, the pathw|  54 57 49 43 45 2C 20 54 48 45 20 50 41 54 48 57
00003930  BE A6 72 B1 BE AD AD B0 A8 AC DF BE B1 BB DF BC  |ay.narrows and c|  41 59 8D 4E 41 52 52 4F 57 53 20 41 4E 44 20 43
00003940  B0 B2 BA AC DF AB B0 DF BE B1 DF BE BD AD AA AF  |omes to an abrup|  4F 4D 45 53 20 54 4F 20 41 4E 20 41 42 52 55 50
00003950  AB DF BA B1 BB D1 DF 2B B7 BA 72 BE AD BA BE DF  |t end. The.area |  54 20 45 4E 44 2E 20 D4 48 45 8D 41 52 45 41 20
00003960  B6 AC DF A9 BA AD A6 DF BB B6 AD AB A6 DF BE B1  |is very dirty an|  49 53 20 56 45 52 59 20 44 49 52 54 59 20 41 4E
00003970  BB DF BB AA AC AB A6 D1 DF 3E B7 BA BE BB DF B0  |d dusty. Ahead o|  44 20 44 55 53 54 59 2E 20 C1 48 45 41 44 20 4F
00003980  B9 72 A6 B0 AA D3 DF AB B7 BA AD BA DF B6 AC DF  |f.you, there is |  46 8D 59 4F 55 2C 20 54 48 45 52 45 20 49 53 20
00003990  BE DF A8 BE B3 B3 DF B0 B9 DF AC B0 B3 B6 BB DF  |a wall of solid |  41 20 57 41 4C 4C 20 4F 46 20 53 4F 4C 49 44 20
000039A0  AD B0 BC B4 DF A8 B7 B6 BC B7 B3 B0 B0 B4 AC DF  |rock whichlooks |  52 4F 43 4B 20 57 48 49 43 48 4C 4F 4F 4B 53 20
000039B0  B6 B2 AF AD BA B8 B1 BE BD B3 BA D1 FF 2B B7 BA  |impregnable..The|  49 4D 50 52 45 47 4E 41 42 4C 45 2E 00 D4 48 45
000039C0  DF BC B0 AD AD B6 BB B0 AD DF BA B1 BB AC DF B7  | corridor ends h|  20 43 4F 52 52 49 44 4F 52 20 45 4E 44 53 20 48
000039D0  BA AD BA D1 DF 26 B0 AA DF B9 BE BC BA DF BE 72  |ere. You face a.|  45 52 45 2E 20 D9 4F 55 20 46 41 43 45 20 41 8D
000039E0  AC B2 B0 B0 AB B7 DF B9 BA BE AB AA AD BA B3 BA  |smooth featurele|  53 4D 4F 4F 54 48 20 46 45 41 54 55 52 45 4C 45
000039F0  AC AC DF A8 BE B3 B3 DF B0 B9 DF AC B0 B3 B6 BB  |ss wall of solid|  53 53 20 57 41 4C 4C 20 4F 46 20 53 4F 4C 49 44
00003A00  DF B2 BA AB BE B3 D1 FF 2B B7 B6 AC DF B6 AC DF  | metal..This is |  20 4D 45 54 41 4C 2E 00 D4 48 49 53 20 49 53 20
00003A10  BE DF B3 B0 B1 B8 DF BC B0 B1 B1 BA BC AB B6 B1  |a long connectin|  41 20 4C 4F 4E 47 20 43 4F 4E 4E 45 43 54 49 4E
00003A20  B8 DF B1 B0 AD AB B7 D0 AC B0 AA AB B7 72 BC B0  |g north/south.co|  47 20 4E 4F 52 54 48 2F 53 4F 55 54 48 8D 43 4F
00003A30  AD AD B6 BB B0 AD D1 FF 2B B7 B6 AC DF BE AF AF  |rridor..This app|  52 52 49 44 4F 52 2E 00 D4 48 49 53 20 41 50 50
00003A40  BA BE AD AC DF AB B0 DF BD BA DF BE DF B2 BA BB  |ears to be a med|  45 41 52 53 20 54 4F 20 42 45 20 41 20 4D 45 44
00003A50  B6 BC BE B3 DF B3 BE BD B0 AD BE AB B0 AD A6 D1  |ical laboratory.|  49 43 41 4C 20 4C 41 42 4F 52 41 54 4F 52 59 2E
00003A60  2B B7 BA DF B0 B1 B3 A6 DF BC B3 AA BA DF B6 AC  |The only clue is|  D4 48 45 20 4F 4E 4C 59 20 43 4C 55 45 20 49 53
00003A70  DF AB B7 BA DF BC B0 AB AC DF BE AB DF AB B7 BA  | the cots at the|  20 54 48 45 20 43 4F 54 53 20 41 54 20 54 48 45
00003A80  72 B1 B0 AD AB B7 BA BE AC AB DF BA B1 BB DF B0  |.northeast end o|  8D 4E 4F 52 54 48 45 41 53 54 20 45 4E 44 20 4F
00003A90  B9 DF AB B7 BA DF AD B0 B0 B2 D1 DF 3A BE BC B7  |f the room. Each|  46 20 54 48 45 20 52 4F 4F 4D 2E 20 C5 41 43 48
00003AA0  DF BC B0 AB DF B7 BE AC 72 BE DF AC BC AD BA BA  | cot has.a scree|  20 43 4F 54 20 48 41 53 8D 41 20 53 43 52 45 45
00003AB0  B1 DF BE BD B0 A9 BA DF B6 AB DF AB B7 BE AB DF  |n above it that |  4E 20 41 42 4F 56 45 20 49 54 20 54 48 41 54 20
00003AC0  A8 B0 AA B3 BB DF AF AD B0 BD BE BD B3 A6 72 BD  |would probably.b|  57 4F 55 4C 44 20 50 52 4F 42 41 42 4C 59 8D 42
00003AD0  BA DF AA AC BA BB DF AB B0 DF BB B6 AC AF B3 BE  |e used to displa|  45 20 55 53 45 44 20 54 4F 20 44 49 53 50 4C 41
00003AE0  A6 DF AB B7 BA DF AF BE AB B6 BA B1 AB D8 AC DF  |y the patient's |  59 20 54 48 45 20 50 41 54 49 45 4E 54 27 53 20
00003AF0  A9 B6 AB BE B3 72 AC B6 B8 B1 AC D1 72 72 30 B1  |vital.signs...On|  56 49 54 41 4C 8D 53 49 47 4E 53 2E 8D 8D CF 4E
00003B00  DF BE DF AB BE BD B3 BA DF B6 B1 DF BE DF BC B0  | a table in a co|  20 41 20 54 41 42 4C 45 20 49 4E 20 41 20 43 4F
00003B10  AD B1 BA AD D3 DF AB B7 BA AD BA DF BE AD BA DF  |rner, there are |  52 4E 45 52 2C 20 54 48 45 52 45 20 41 52 45 20
00003B20  BE 72 B1 AA B2 BD BA AD DF B0 B9 DF AC AB AD BE  |a.number of stra|  41 8D 4E 55 4D 42 45 52 20 4F 46 20 53 54 52 41
00003B30  B1 B8 BA B3 A6 D2 AC B7 BE AF BA BB DF B9 B3 BE  |ngely-shaped fla|  4E 47 45 4C 59 2D 53 48 41 50 45 44 20 46 4C 41
00003B40  AC B4 AC DF BE B1 BB 72 AB AA BD B6 B1 B8 DF A8  |sks and.tubing w|  53 4B 53 20 41 4E 44 8D 54 55 42 49 4E 47 20 57
00003B50  B7 B6 BC B7 DF BE AD BA DF AF AD B0 BD BE BD B3  |hich are probabl|  48 49 43 48 20 41 52 45 20 50 52 4F 42 41 42 4C
00003B60  A6 DF AA AC BA BB DF AB B0 72 B6 AC B0 B3 BE AB  |y used to.isolat|  59 20 55 53 45 44 20 54 4F 8D 49 53 4F 4C 41 54
00003B70  BA DF BE B1 AB B6 B8 BA B1 AC DF BE B1 BB DF BD  |e antigens and b|  45 20 41 4E 54 49 47 45 4E 53 20 41 4E 44 20 42
00003B80  BE BC AB BA AD B6 BE D1 72 72 2B B7 BA AD BA DF  |acteria...There |  41 43 54 45 52 49 41 2E 8D 8D D4 48 45 52 45 20
00003B90  B6 AC DF BE DF AF BE B1 BA B3 DF B0 B1 DF AB B7  |is a panel on th|  49 53 20 41 20 50 41 4E 45 4C 20 4F 4E 20 54 48
00003BA0  BA DF BA BE AC AB DF A8 BE B3 B3 DF A8 B6 AB B7  |e east wall with|  45 20 45 41 53 54 20 57 41 4C 4C 20 57 49 54 48
00003BB0  72 BE DF BD AA AB AB B0 B1 DF BE B1 BB DF BE DF  |.a button and a |  8D 41 20 42 55 54 54 4F 4E 20 41 4E 44 20 41 20
00003BC0  BD BA BE BB DF BE BD B0 A9 BA DF B6 AB D1 DF 2B  |bead above it. T|  42 45 41 44 20 41 42 4F 56 45 20 49 54 2E 20 D4
00003BD0  B7 BA AD BA 72 BE AD BA DF BA A7 B6 AB AC DF AB  |here.are exits t|  48 45 52 45 8D 41 52 45 20 45 58 49 54 53 20 54
00003BE0  B0 DF AB B7 BA DF AC B0 AA AB B7 BA BE AC AB DF  |o the southeast |  4F 20 54 48 45 20 53 4F 55 54 48 45 41 53 54 20
00003BF0  BE B1 BB DF AC B0 AA AB B7 D1 FF 26 B0 AA DF B7  |and south..You h|  41 4E 44 20 53 4F 55 54 48 2E 00 D9 4F 55 20 48
00003C00  BE A9 BA DF BA B1 AB BA AD BA BB DF AB B7 BA DF  |ave entered the |  41 56 45 20 45 4E 54 45 52 45 44 20 54 48 45 20
00003C10  BC B0 B1 AB AD B0 B3 DF AD B0 B0 B2 DF B9 B0 AD  |control room for|  43 4F 4E 54 52 4F 4C 20 52 4F 4F 4D 20 46 4F 52
00003C20  72 AB B7 BA DF B9 B0 AA AD DF B2 BE BC B7 B6 B1  |.the four machin|  8D 54 48 45 20 46 4F 55 52 20 4D 41 43 48 49 4E
00003C30  BA AC DF B6 B1 DF AB B7 BA DF AF AD BA A9 B6 B0  |es in the previo|  45 53 20 49 4E 20 54 48 45 20 50 52 45 56 49 4F
00003C40  AA AC DF AD B0 B0 B2 D1 72 2B B7 BA DF B0 B1 B3  |us room..The onl|  55 53 20 52 4F 4F 4D 2E 8D D4 48 45 20 4F 4E 4C
00003C50  A6 DF BA A7 B6 AB DF B6 AC DF AB B0 DF AB B7 BA  |y exit is to the|  59 20 45 58 49 54 20 49 53 20 54 4F 20 54 48 45
00003C60  DF B1 B0 AD AB B7 A8 BA AC AB D1 DF 30 B1 72 AB  | northwest. On.t|  20 4E 4F 52 54 48 57 45 53 54 2E 20 CF 4E 8D 54
00003C70  B7 BA DF B1 B0 AD AB B7 DF A8 BE B3 B3 DF AB B7  |he north wall th|  48 45 20 4E 4F 52 54 48 20 57 41 4C 4C 20 54 48
00003C80  BA AD BA DF B6 AC DF BE DF BC B0 B1 AB AD B0 B3  |ere is a control|  45 52 45 20 49 53 20 41 20 43 4F 4E 54 52 4F 4C
00003C90  DF AF BE B1 BA B3 72 A8 B6 AB B7 DF B9 B0 AA AD  | panel.with four|  20 50 41 4E 45 4C 8D 57 49 54 48 20 46 4F 55 52
00003CA0  DF AD BA BE BB B0 AA AB AC DF BE B1 BB DF B9 B0  | readouts and fo|  20 52 45 41 44 4F 55 54 53 20 41 4E 44 20 46 4F
00003CB0  AA AD DF BD AA AB AB B0 B1 AC 72 D7 B0 B1 BA DF  |ur buttons.(one |  55 52 20 42 55 54 54 4F 4E 53 8D 28 4F 4E 45 20
00003CC0  B9 B0 AD DF BA BE BC B7 DF B2 BE BC B7 B6 B1 BA  |for each machine|  46 4F 52 20 45 41 43 48 20 4D 41 43 48 49 4E 45
00003CD0  D6 D1 FF 2B B7 B6 AC DF AD B0 B0 B2 DF AC BA BA  |)..This room see|  29 2E 00 D4 48 49 53 20 52 4F 4F 4D 20 53 45 45
00003CE0  B2 AC DF AB B0 DF BD BA DF BE DF AC AF BE BC BA  |ms to be a space|  4D 53 20 54 4F 20 42 45 20 41 20 53 50 41 43 45
00003CF0  AC B7 B6 AF 72 B7 BE B1 B8 BA AD D1 DF 36 AB DF  |ship.hanger. It |  53 48 49 50 8D 48 41 4E 47 45 52 2E 20 C9 54 20
00003D00  B6 AC DF BE DF A9 BA AD A6 DF B3 BE AD B8 BA DF  |is a very large |  49 53 20 41 20 56 45 52 59 20 4C 41 52 47 45 20
00003D10  BB B0 B2 BA D2 AC B7 BE AF BA BB 72 AD B0 B0 B2  |dome-shaped.room|  44 4F 4D 45 2D 53 48 41 50 45 44 8D 52 4F 4F 4D
00003D20  DF A8 B6 AB B7 DF A8 B7 BE AB DF B3 B0 B0 B4 AC  | with what looks|  20 57 49 54 48 20 57 48 41 54 20 4C 4F 4F 4B 53
00003D30  DF AB B0 DF BD BA DF B3 BE AD B8 BA DF BB B0 B0  | to be large doo|  20 54 4F 20 42 45 20 4C 41 52 47 45 20 44 4F 4F
00003D40  AD AC 72 B6 B1 DF AB B7 BA DF BC BA B6 B3 B6 B1  |rs.in the ceilin|  52 53 8D 49 4E 20 54 48 45 20 43 45 49 4C 49 4E
00003D50  B8 DF AB B7 BE AB DF BC BE B1 DF AD B0 AB BE AB  |g that can rotat|  47 20 54 48 41 54 20 43 41 4E 20 52 4F 54 41 54
00003D60  BA DF B0 AF BA B1 DF BE B1 BB 72 BC B3 B0 AC BA  |e open and.close|  45 20 4F 50 45 4E 20 41 4E 44 8D 43 4C 4F 53 45
00003D70  BB D1 DF 2B B7 BA AD BA DF BE AD BA DF B9 B0 AA  |d. There are fou|  44 2E 20 D4 48 45 52 45 20 41 52 45 20 46 4F 55
00003D80  AD DF BE AD BA BE AC DF AC BA AB DF BE AC B6 BB  |r areas set asid|  52 20 41 52 45 41 53 20 53 45 54 20 41 53 49 44
00003D90  BA 72 B9 B0 AD DF AB B7 BA DF AC AF BE BC BA AC  |e.for the spaces|  45 8D 46 4F 52 20 54 48 45 20 53 50 41 43 45 53
00003DA0  B7 B6 AF AC DF BD AA AB DF B0 B1 B3 A6 DF B0 B1  |hips but only on|  48 49 50 53 20 42 55 54 20 4F 4E 4C 59 20 4F 4E
00003DB0  BA DF B6 AC 72 B0 BC BC AA AF B6 BA BB DF BE AB  |e is.occupied at|  45 20 49 53 8D 4F 43 43 55 50 49 45 44 20 41 54
00003DC0  DF AB B7 BA DF B2 B0 B2 BA B1 AB D1 DF 2B B7 BA  | the moment. The|  20 54 48 45 20 4D 4F 4D 45 4E 54 2E 20 D4 48 45
00003DD0  DF AD B0 B0 B2 DF B6 AC 72 BD BA B6 B1 B8 DF B3  | room is.being l|  20 52 4F 4F 4D 20 49 53 8D 42 45 49 4E 47 20 4C
00003DE0  B6 AB DF B9 AD B0 B2 DF BE B1 DF AA B1 B4 B1 B0  |it from an unkno|  49 54 20 46 52 4F 4D 20 41 4E 20 55 4E 4B 4E 4F
00003DF0  A8 B1 DF AC B0 AA AD BC BA D1 DF 2B B7 BA AD BA  |wn source. There|  57 4E 20 53 4F 55 52 43 45 2E 20 D4 48 45 52 45
00003E00  72 B6 AC DF BE DF AC B0 AA AB B7 BA AD B1 DF BA  |.is a southern e|  8D 49 53 20 41 20 53 4F 55 54 48 45 52 4E 20 45
00003E10  A7 B6 AB DF BE B1 BB DF AB B7 BA DF AC AF BE BC  |xit and the spac|  58 49 54 20 41 4E 44 20 54 48 45 20 53 50 41 43
00003E20  BA AC B7 B6 AF DF B6 AC 72 AB B0 DF AB B7 BA DF  |eship is.to the |  45 53 48 49 50 20 49 53 8D 54 4F 20 54 48 45 20
00003E30  B1 B0 AD AB B7 BA BE AC AB D1 FF 26 B0 AA DF BE  |northeast..You a|  4E 4F 52 54 48 45 41 53 54 2E 00 D9 4F 55 20 41
00003E40  AD BA DF B1 B0 A8 DF B6 B1 AC B6 BB BA DF AB B7  |re now inside th|  52 45 20 4E 4F 57 20 49 4E 53 49 44 45 20 54 48
00003E50  BA DF AC AF BE BC BA AC B7 B6 AF D1 DF 2B B7 BA  |e spaceship. The|  45 20 53 50 41 43 45 53 48 49 50 2E 20 D4 48 45
00003E60  72 AC B7 B6 AF DF B6 AC DF B0 B1 B3 A6 DF B3 BE  |.ship is only la|  8D 53 48 49 50 20 49 53 20 4F 4E 4C 59 20 4C 41
00003E70  AD B8 BA DF BA B1 B0 AA B8 B7 DF AB B0 DF AC BA  |rge enough to se|  52 47 45 20 45 4E 4F 55 47 48 20 54 4F 20 53 45
00003E80  AD A9 B6 BC BA DF AB A8 B0 B7 BE BD B6 AB BE B1  |rvice twohabitan|  52 56 49 43 45 20 54 57 4F 48 41 42 49 54 41 4E
00003E90  AB AC D1 DF 2B B7 BA AD BA DF BE AD BA DF AB A8  |ts. There are tw|  54 53 2E 20 D4 48 45 52 45 20 41 52 45 20 54 57
00003EA0  B0 DF BC B0 B1 AC B0 B3 BA DF AC BA BE AB AC 72  |o console seats.|  4F 20 43 4F 4E 53 4F 4C 45 20 53 45 41 54 53 8D
00003EB0  BD A6 DF AB B7 BA DF B2 BE B6 B1 DF BC B0 B1 AB  |by the main cont|  42 59 20 54 48 45 20 4D 41 49 4E 20 43 4F 4E 54
00003EC0  AD B0 B3 AC DF BE B1 BB DF AB A8 B0 DF BC A6 B3  |rols and two cyl|  52 4F 4C 53 20 41 4E 44 20 54 57 4F 20 43 59 4C
00003ED0  B6 B1 BB AD B6 BC BE B3 BC B7 BE B2 BD BA AD AC  |indricalchambers|  49 4E 44 52 49 43 41 4C 43 48 41 4D 42 45 52 53
00003EE0  DF BD BA B7 B6 B1 BB DF AB B7 BA B2 D1 DF 3A BE  | behind them. Ea|  20 42 45 48 49 4E 44 20 54 48 45 4D 2E 20 C5 41
00003EF0  BC B7 DF BC B7 BE B2 BD BA AD DF B6 AC 72 B2 BE  |ch chamber is.ma|  43 48 20 43 48 41 4D 42 45 52 20 49 53 8D 4D 41
00003F00  BB BA DF AA AF DF B0 B9 DF AB A8 B0 DF B7 BE B3  |de up of two hal|  44 45 20 55 50 20 4F 46 20 54 57 4F 20 48 41 4C
00003F10  A9 BA AC D3 DF B0 B1 BA DF B7 BE B3 B9 DF B6 AC  |ves, one half is|  56 45 53 2C 20 4F 4E 45 20 48 41 4C 46 20 49 53
00003F20  72 AC AB BE AB B6 B0 B1 BE AD A6 DF D7 BE AB AB  |.stationary (att|  8D 53 54 41 54 49 4F 4E 41 52 59 20 28 41 54 54
00003F30  BE BC B7 BA BB DF AB B0 DF AB B7 BA DF B8 AD B0  |ached to the gro|  41 43 48 45 44 20 54 4F 20 54 48 45 20 47 52 4F
00003F40  AA B1 BB D6 DF BE B1 BB 72 AB B7 BA DF B0 AB B7  |und) and.the oth|  55 4E 44 29 20 41 4E 44 8D 54 48 45 20 4F 54 48
00003F50  BA AD DF B6 AC DF BC B3 BA BE AD DF BE B1 BB DF  |er is clear and |  45 52 20 49 53 20 43 4C 45 41 52 20 41 4E 44 20
00003F60  B2 B0 A9 BE BD B3 BA DF BD A6 DF BE 72 B7 B6 B1  |movable by a.hin|  4D 4F 56 41 42 4C 45 20 42 59 20 41 8D 48 49 4E
00003F70  B8 BA DF AB B7 BE AB DF B6 AC DF BE AB AB BE BC  |ge that is attac|  47 45 20 54 48 41 54 20 49 53 20 41 54 54 41 43
00003F80  B7 BA BB DF AB B0 DF AB B7 BA DF B9 B6 A7 BA BB  |hed to the fixed|  48 45 44 20 54 4F 20 54 48 45 20 46 49 58 45 44
00003F90  72 B7 BE B3 B9 D1 FF 26 B0 AA DF BE AD BA DF B1  |.half..You are n|  8D 48 41 4C 46 2E 00 D9 4F 55 20 41 52 45 20 4E
00003FA0  B0 A8 DF B0 AA AB AC B6 BB BA DF AB B7 BA DF AC  |ow outside the s|  4F 57 20 4F 55 54 53 49 44 45 20 54 48 45 20 53
00003FB0  AF BE BC BA AC B7 B6 AF D1 DF 39 AD B0 B2 72 AB  |paceship. From.t|  50 41 43 45 53 48 49 50 2E 20 C6 52 4F 4D 8D 54
00003FC0  B7 BA DF B0 AA AB AC B6 BB BA D3 DF B6 AB DF B3  |he outside, it l|  48 45 20 4F 55 54 53 49 44 45 2C 20 49 54 20 4C
00003FD0  B0 B0 B4 AC DF AB B0 DF BD BA DF B6 B1 DF B8 B0  |ooks to be in go|  4F 4F 4B 53 20 54 4F 20 42 45 20 49 4E 20 47 4F
00003FE0  B0 BB 72 A8 B0 AD B4 B6 B1 B8 DF B0 AD BB BA AD  |od.working order|  4F 44 8D 57 4F 52 4B 49 4E 47 20 4F 52 44 45 52
00003FF0  DF BD AA AB DF B3 B0 B0 B4 AC DF BC BE B1 DF BD  | but looks can b|  20 42 55 54 20 4C 4F 4F 4B 53 20 43 41 4E 20 42
00004000  BA 72 BB BA BC BA B6 A9 B6 B1 B8 DE DF 35 AA BB  |e.deceiving! Jud|  45 8D 44 45 43 45 49 56 49 4E 47 21 20 CA 55 44
00004010  B8 B6 B1 B8 DF BD A6 DF B6 AB AC DF AC B6 A5 BA  |ging by its size|  47 49 4E 47 20 42 59 20 49 54 53 20 53 49 5A 45
00004020  D3 DF AB B7 BA 72 AC B7 B6 AF DF B2 AA AC AB DF  |, the.ship must |  2C 20 54 48 45 8D 53 48 49 50 20 4D 55 53 54 20
00004030  BD BA DF BE DF AC B2 BE B3 B3 DF BC AD AA B6 AC  |be a small cruis|  42 45 20 41 20 53 4D 41 4C 4C 20 43 52 55 49 53
00004040  BA AD D1 DF 2B B7 BA AD BA DF B6 AC 72 BE B1 DF  |er. There is.an |  45 52 2E 20 D4 48 45 52 45 20 49 53 8D 41 4E 20
00004050  BA A7 B6 AB DF AB B0 DF AB B7 BA DF AC B0 AA AB  |exit to the sout|  45 58 49 54 20 54 4F 20 54 48 45 20 53 4F 55 54
00004060  B7 A8 BA AC AB D1 FF 95 21 FA 24 56 26 12 27 0E  |hwest..J~.{.Y.X.|  48 57 45 53 54 2E 00 6A DE 05 DB A9 D9 ED D8 F1
00004070  28 72 29 7C 2A 36 2B 31 2C 2E 2D 37 2E A4 2E D7  |W.V.UITNSQRHQ[Q(|  D7 8D D6 83 D5 C9 D4 CE D3 D1 D2 C8 D1 5B D1 28
00004080  2E D8 2E D9 2E DA 2E DB 2E DC 2E DD 2E DE 2E DF  |Q'Q&Q%Q$Q#Q"Q!Q |  D1 27 D1 26 D1 25 D1 24 D1 23 D1 22 D1 21 D1 20
00004090  2E E0 2E E1 2E E2 2E E3 2E E4 2E E5 2E AD 2F 7F  |Q.Q.Q.Q.Q.Q.QrP.|  D1 1F D1 1E D1 1D D1 1C D1 1B D1 1A D1 52 D0 80
000040A0  31 A4 32 BC 33 BF 34 89 37 12 39 BD 39 08 3A 38  |N[McL@KVH.FbF.EG|  CE 5B CD 43 CC 40 CB 76 C8 ED C6 42 C6 F7 C5 C7
000040B0  3A FB 3B D3 3C 3B 3E 97 3F 26 B0 AA DF AC BA BA  |E.D,CDAH`You see|  C5 04 C4 2C C3 C4 C1 68 C0 D9 4F 55 20 53 45 45
000040C0  DF B1 B0 AB B7 B6 B1 B8 DF AC AF BA BC B6 BE B3  | nothing special|  20 4E 4F 54 48 49 4E 47 20 53 50 45 43 49 41 4C
000040D0  D1 FF 2B B7 BA AD BA DF B6 AC DF B1 B0 DF BA A7  |..There is no ex|  2E 00 D4 48 45 52 45 20 49 53 20 4E 4F 20 45 58
000040E0  B6 AB DF BB B0 A8 B1 DF B9 AD B0 B2 DF B7 BA AD  |it down from her|  49 54 20 44 4F 57 4E 20 46 52 4F 4D 20 48 45 52
000040F0  BA DF AA B1 B3 BA AC AC 72 A6 B0 AA DF A8 BE B1  |e unless.you wan|  45 20 55 4E 4C 45 53 53 8D 59 4F 55 20 57 41 4E
00004100  AB DF AB B0 DF A8 BE B3 B4 DF B6 B1 AB B0 DF AB  |t to walk into t|  54 20 54 4F 20 57 41 4C 4B 20 49 4E 54 4F 20 54
00004110  B7 BA DF B7 BE B1 BB AC DF B0 B9 DF BE B1 72 BE  |he hands of an.a|  48 45 20 48 41 4E 44 53 20 4F 46 20 41 4E 8D 41
00004120  B1 B8 AD A6 DF B2 B0 BD DE FF 3E AC DF A6 B0 AA  |ngry mob!.As you|  4E 47 52 59 20 4D 4F 42 21 00 C1 53 20 59 4F 55
00004130  DF AB B0 AA BC B7 DF AB B7 BA DF BA B2 BA AD BE  | touch the emera|  20 54 4F 55 43 48 20 54 48 45 20 45 4D 45 52 41
00004140  B3 BB DF B1 B0 AC BA DF B0 B1 DF AB B7 BA 72 AC  |ld nose on the.s|  4C 44 20 4E 4F 53 45 20 4F 4E 20 54 48 45 8D 53
00004150  BA AD AF BA B1 AB D8 AC DF B7 BA BE BB D3 DF AB  |erpent's head, t|  45 52 50 45 4E 54 27 53 20 48 45 41 44 2C 20 54
00004160  B7 BA DF BE B3 AB BE AD DF BB B6 AC BE AF AF BA  |he altar disappe|  48 45 20 41 4C 54 41 52 20 44 49 53 41 50 50 45
00004170  BE AD AC 72 BE B1 BB DF BE DF BB BA AC BC BA B1  |ars.and a descen|  41 52 53 8D 41 4E 44 20 41 20 44 45 53 43 45 4E
00004180  BB B6 B1 B8 DF AC AB BE B6 AD A8 BE A6 DF BE AF  |ding stairway ap|  44 49 4E 47 20 53 54 41 49 52 57 41 59 20 41 50
00004190  AF BA BE AD AC D1 FF 28 B7 B6 B3 BA DF BA A7 BE  |pears..While exa|  50 45 41 52 53 2E 00 D7 48 49 4C 45 20 45 58 41
000041A0  B2 B6 B1 B6 B1 B8 DF AB B7 BA DF B7 B0 AD AD B6  |mining the horri|  4D 49 4E 49 4E 47 20 54 48 45 20 48 4F 52 52 49
000041B0  B9 B6 BC DF AC BA AD AF BA B1 AB D8 AC 72 B7 BA  |fic serpent's.he|  46 49 43 20 53 45 52 50 45 4E 54 27 53 8D 48 45
000041C0  BE BB D3 DF A6 B0 AA DF B1 B0 AB B6 BC BA DF AB  |ad, you notice t|  41 44 2C 20 59 4F 55 20 4E 4F 54 49 43 45 20 54
000041D0  B7 BE AB DF AB B7 BA DF BA B2 BA AD BE B3 BB DF  |hat the emerald |  48 41 54 20 54 48 45 20 45 4D 45 52 41 4C 44 20
000041E0  B6 AC 72 B2 B0 A9 BA BE BD B3 BA D1 FF 2B B7 BA  |is.moveable..The|  49 53 8D 4D 4F 56 45 41 42 4C 45 2E 00 D4 48 45
000041F0  DF B1 BE AB B6 A9 BA AC DF BE AD BA DF BD BA BC  | natives are bec|  20 4E 41 54 49 56 45 53 20 41 52 45 20 42 45 43
00004200  B0 B2 B6 B1 B8 DF A9 BA AD A6 DF BE B1 B8 AD A6  |oming very angry|  4F 4D 49 4E 47 20 56 45 52 59 20 41 4E 47 52 59
00004210  DE FF 2B B7 BA DF B1 BE AB B6 A9 BA AC DF BE AD  |!.The natives ar|  21 00 D4 48 45 20 4E 41 54 49 56 45 53 20 41 52
00004220  BA DF BD BA BC B0 B2 B6 B1 B8 DF B3 B0 AA BB DF  |e becoming loud |  45 20 42 45 43 4F 4D 49 4E 47 20 4C 4F 55 44 20
00004230  BE B1 BB 72 A9 B6 B0 B3 BA B1 AB D1 DF 2B B7 BA  |and.violent. The|  41 4E 44 8D 56 49 4F 4C 45 4E 54 2E 20 D4 48 45
00004240  A6 DF BE AD BA DF AB B7 AD B0 A8 B6 B1 B8 DF A9  |y are throwing v|  59 20 41 52 45 20 54 48 52 4F 57 49 4E 47 20 56
00004250  BE AD B6 B0 AA AC 72 AD B0 AB AB BA B1 DF B9 AD  |arious.rotten fr|  41 52 49 4F 55 53 8D 52 4F 54 54 45 4E 20 46 52
00004260  AA B6 AB AC DF BE B1 BB DF A9 BA B8 BA AB BE BD  |uits and vegetab|  55 49 54 53 20 41 4E 44 20 56 45 47 45 54 41 42
00004270  B3 BA AC DF BE AB DF A6 B0 AA DE FF 36 AB DF AC  |les at you!.It s|  4C 45 53 20 41 54 20 59 4F 55 21 00 C9 54 20 53
00004280  BA BA B2 AC DF AB B7 BE AB DF AB B7 BA DF B1 BE  |eems that the na|  45 45 4D 53 20 54 48 41 54 20 54 48 45 20 4E 41
00004290  AB B6 A9 BA AC DF B7 BE A9 BA DF B7 BE BB 72 BA  |tives have had.e|  54 49 56 45 53 20 48 41 56 45 20 48 41 44 8D 45
000042A0  B1 B0 AA B8 B7 DF B0 B9 DF A6 B0 AA AD DF AC B7  |nough of your sh|  4E 4F 55 47 48 20 4F 46 20 59 4F 55 52 20 53 48
000042B0  BA B1 BE B1 B6 B8 BE B1 AC D1 DF 2B B7 BA A6 DF  |enanigans. They |  45 4E 41 4E 49 47 41 4E 53 2E 20 D4 48 45 59 20
000042C0  BE AD BA 72 BC B0 B2 AF B3 BA AB BA B3 A6 DF AC  |are.completely s|  41 52 45 8D 43 4F 4D 50 4C 45 54 45 4C 59 20 53
000042D0  AA AD AD B0 AA B1 BB B6 B1 B8 DF A6 B0 AA D1 DF  |urrounding you. |  55 52 52 4F 55 4E 44 49 4E 47 20 59 4F 55 2E 20
000042E0  2B B7 BA E1 FA 72 AC BC AD BA BE B2 B6 B1 B8 DF  |The...screaming |  D4 48 45 1E 05 8D 53 43 52 45 41 4D 49 4E 47 20
000042F0  B2 BE AC AC DF B0 B9 DF AF BA B0 AF B3 BA DF BA  |mass of people e|  4D 41 53 53 20 4F 46 20 50 45 4F 50 4C 45 20 45
00004300  B1 B8 AA B3 B9 DF A6 B0 AA DF BE B1 BB 72 BE AC  |ngulf you and.as|  4E 47 55 4C 46 20 59 4F 55 20 41 4E 44 8D 41 53
00004310  DF A6 B0 AA DF B9 BA BA B3 DF BE DF B4 B1 B6 B9  | you feel a knif|  20 59 4F 55 20 46 45 45 4C 20 41 20 4B 4E 49 46
00004320  BA DF B6 B1 DF A6 B0 AA AD DF AC B6 BB BA D3 DF  |e in your side, |  45 20 49 4E 20 59 4F 55 52 20 53 49 44 45 2C 20
00004330  A6 B0 AA 72 AD BA BE B3 B6 A5 BA DF AB B7 BE AB  |you.realize that|  59 4F 55 8D 52 45 41 4C 49 5A 45 20 54 48 41 54
00004340  DF A6 B0 AA DF B7 BE A9 BA DF B1 B0 AB DF AF BE  | you have not pa|  20 59 4F 55 20 48 41 56 45 20 4E 4F 54 20 50 41
00004350  AC AC BA BB DF AB B7 BA 72 AB BA AC AB D1 DF 36  |ssed the.test. I|  53 53 45 44 20 54 48 45 8D 54 45 53 54 2E 20 C9
00004360  B1 DF B9 BE BC AB D3 DF A6 B0 AA DF B7 BE A9 BA  |n fact, you have|  4E 20 46 41 43 54 2C 20 59 4F 55 20 48 41 56 45
00004370  DF B9 BE B6 B3 BA BB 72 B2 B6 AC BA AD BE BD B3  | failed.miserabl|  20 46 41 49 4C 45 44 8D 4D 49 53 45 52 41 42 4C
00004380  A6 DF BE B1 BB DF BC B0 B2 AF B3 BA AB BA B3 A6  |y and completely|  59 20 41 4E 44 20 43 4F 4D 50 4C 45 54 45 4C 59
00004390  D1 72 72 3E AC DF AB B7 BA DF BA BD BD DF B0 B9  |...As the ebb of|  2E 8D 8D C1 53 20 54 48 45 20 45 42 42 20 4F 46
000043A0  DF B3 B6 B9 BA DF B3 BA BE A9 BA AC DF A6 B0 AA  | life leaves you|  20 4C 49 46 45 20 4C 45 41 56 45 53 20 59 4F 55
000043B0  AD DF BD B0 BB A6 D3 DF A6 B0 AA B4 B1 B0 A8 DF  |r body, youknow |  52 20 42 4F 44 59 2C 20 59 4F 55 4B 4E 4F 57 20
000043C0  AB B7 BE AB DF A6 B0 AA DF A8 B6 B3 B3 DF B1 BA  |that you will ne|  54 48 41 54 20 59 4F 55 20 57 49 4C 4C 20 4E 45
000043D0  A9 BA AD DF AC BA BA DF BE B1 BB DF AB B0 AA BC  |ver see and touc|  56 45 52 20 53 45 45 20 41 4E 44 20 54 4F 55 43
000043E0  B7 72 AB B7 BA DF B2 BE AD A9 BA B3 AC DF B0 B9  |h.the marvels of|  48 8D 54 48 45 20 4D 41 52 56 45 4C 53 20 4F 46
000043F0  DF AB B7 BA DF BE B1 BC B6 BA B1 AB DF 3E A5 AB  | the ancient Azt|  20 54 48 45 20 41 4E 43 49 45 4E 54 20 C1 5A 54
00004400  BA BC AC D1 FF 3E AC DF A6 B0 AA DF AB BE B4 BA  |ecs..As you take|  45 43 53 2E 00 C1 53 20 59 4F 55 20 54 41 4B 45
00004410  DF AB B7 BA DF AD AA BD B6 BA AC D3 DF AB B7 BA  | the rubies, the|  20 54 48 45 20 52 55 42 49 45 53 2C 20 54 48 45
00004420  DF B1 BE AB B6 A9 BA AC 72 AC AA AD AD B0 AA B1  | natives.surroun|  20 4E 41 54 49 56 45 53 8D 53 55 52 52 4F 55 4E
00004430  BB DF A6 B0 AA D1 DF 26 B0 AA DF B4 B1 B0 A8 DF  |d you. You know |  44 20 59 4F 55 2E 20 D9 4F 55 20 4B 4E 4F 57 20
00004440  AB B7 BE AB DF A6 B0 AA DF B7 BE A9 BA 72 BB BA  |that you have.de|  54 48 41 54 20 59 4F 55 20 48 41 56 45 8D 44 45
00004450  AC BA BC AD BE AB BA BB DF AB B7 BA B6 AD DF B7  |secrated their h|  53 45 43 52 41 54 45 44 20 54 48 45 49 52 20 48
00004460  B0 B3 A6 DF BE B3 AB BE AD D1 DF 2B B7 BA A6 DF  |oly altar. They |  4F 4C 59 20 41 4C 54 41 52 2E 20 D4 48 45 59 20
00004470  A6 BA B3 B3 72 B0 AA AB DF BE B1 DF B0 B3 BB DF  |yell.out an old |  59 45 4C 4C 8D 4F 55 54 20 41 4E 20 4F 4C 44 20
00004480  BC B7 BE B1 AB DF BE B1 BB DF B4 B6 B3 B3 DF A6  |chant and kill y|  43 48 41 4E 54 20 41 4E 44 20 4B 49 4C 4C 20 59
00004490  B0 AA DE DE DE DE FF 28 B7 B6 B3 BA DF A8 BE B3  |ou!!!!.While wal|  4F 55 21 21 21 21 00 D7 48 49 4C 45 20 57 41 4C
000044A0  B4 B6 B1 B8 DF AB B7 AD B0 AA B8 B7 DF AB B7 BA  |king through the|  4B 49 4E 47 20 54 48 52 4F 55 47 48 20 54 48 45
000044B0  DF BB BE AD B4 DF AB AA B1 B1 BA B3 D3 72 A6 B0  | dark tunnel,.yo|  20 44 41 52 4B 20 54 55 4E 4E 45 4C 2C 8D 59 4F
000044C0  AA DF B1 B0 AB B6 BC BA DF AB B7 BE AB DF AB B7  |u notice that th|  55 20 4E 4F 54 49 43 45 20 54 48 41 54 20 54 48
000044D0  BA DF BD BA BE B2 DF B0 B9 DF A6 B0 AA AD 72 B9  |e beam of your.f|  45 20 42 45 41 4D 20 4F 46 20 59 4F 55 52 8D 46
000044E0  B3 BE AC B7 B3 B6 B8 B7 AB DF B6 AC DF BD BA B6  |lashlight is bei|  4C 41 53 48 4C 49 47 48 54 20 49 53 20 42 45 49
000044F0  B1 B8 DF BE BD AC B0 AD BD BA BB DF BD A6 DF AB  |ng absorbed by t|  4E 47 20 41 42 53 4F 52 42 45 44 20 42 59 20 54
00004500  B7 BA 72 BA B1 B8 AA B3 B9 B6 B1 B8 DF BB BE AD  |he.engulfing dar|  48 45 8D 45 4E 47 55 4C 46 49 4E 47 20 44 41 52
00004510  B4 B1 BA AC AC DE 72 72 3E AB DF AB B7 BA DF B3  |kness!..At the l|  4B 4E 45 53 53 21 8D 8D C1 54 20 54 48 45 20 4C
00004520  BE AC AB DF B2 B0 B2 BA B1 AB D3 DF A6 B0 AA DF  |ast moment, you |  41 53 54 20 4D 4F 4D 45 4E 54 2C 20 59 4F 55 20
00004530  AD BA BE B3 B6 A5 BA DF AB B7 BE AB DF AB B7 BA  |realize that the|  52 45 41 4C 49 5A 45 20 54 48 41 54 20 54 48 45
00004540  B9 B3 B0 B0 AD DF B7 BE AC DF BE DF B8 BE AF B6  |floor has a gapi|  46 4C 4F 4F 52 20 48 41 53 20 41 20 47 41 50 49
00004550  B1 B8 DF B7 B0 B3 BA DF A8 BE B6 AB B6 B1 B8 DF  |ng hole waiting |  4E 47 20 48 4F 4C 45 20 57 41 49 54 49 4E 47 20
00004560  B9 B0 AD DF A6 B0 AA DE 2A B1 B9 B0 AD AB AA B1  |for you!Unfortun|  46 4F 52 20 59 4F 55 21 D5 4E 46 4F 52 54 55 4E
00004570  BE AB BA B3 A6 D3 DF A6 B0 AA DF BB B6 BB DF B1  |ately, you did n|  41 54 45 4C 59 2C 20 59 4F 55 20 44 49 44 20 4E
00004580  B0 AB DF AC AB B0 AF DF AC B0 B0 B1 72 BA B1 B0  |ot stop soon.eno|  4F 54 20 53 54 4F 50 20 53 4F 4F 4E 8D 45 4E 4F
00004590  AA B8 B7 DF BE B1 BB DF A6 B0 AA DF B9 BE B3 B3  |ugh and you fall|  55 47 48 20 41 4E 44 20 59 4F 55 20 46 41 4C 4C
000045A0  DF B6 B1 AB B0 DF AB B7 BA DF B7 B0 B3 BA D1 72  | into the hole..|  20 49 4E 54 4F 20 54 48 45 20 48 4F 4C 45 2E 8D
000045B0  72 39 BE B3 B3 B6 B1 B8 D1 D1 D1 D1 DF B9 BE B3  |.Falling.... fal|  8D C6 41 4C 4C 49 4E 47 2E 2E 2E 2E 20 46 41 4C
000045C0  B3 B6 B1 B8 D1 D1 D1 D1 72 72 2B B7 BA DF BB BE  |ling......The da|  4C 49 4E 47 2E 2E 2E 2E 8D 8D D4 48 45 20 44 41
000045D0  AD B4 B1 BA AC AC DF B6 AC DF AC AB B6 B9 B3 B6  |rkness is stifli|  52 4B 4E 45 53 53 20 49 53 20 53 54 49 46 4C 49
000045E0  B1 B8 DF A6 B0 AA DE DF 26 B0 AA DF B4 B1 B0 A8  |ng you! You know|  4E 47 20 59 4F 55 21 20 D9 4F 55 20 4B 4E 4F 57
000045F0  72 AB B7 BE AB DF AB B7 B6 AC DF B6 AC DF AB B7  |.that this is th|  8D 54 48 41 54 20 54 48 49 53 20 49 53 20 54 48
00004600  BA DF BA B1 BB D1 DF 2B B7 BA DF BB BE AD B4 B1  |e end. The darkn|  45 20 45 4E 44 2E 20 D4 48 45 20 44 41 52 4B 4E
00004610  BA AC AC 72 AC AE AA BA BA A5 BA AC DF AB B7 BA  |ess.squeezes the|  45 53 53 8D 53 51 55 45 45 5A 45 53 20 54 48 45
00004620  DF B3 BE AC AB DF BD AD BA BE AB B7 DF B9 AD B0  | last breath fro|  20 4C 41 53 54 20 42 52 45 41 54 48 20 46 52 4F
00004630  B2 DF A6 B0 AA AD DF B3 AA B1 B8 AC BE B1 BB DF  |m your lungsand |  4D 20 59 4F 55 52 20 4C 55 4E 47 53 41 4E 44 20
00004640  A6 B0 AA DF BB B6 BA DE DE FF 3E AC DF A6 B0 AA  |you die!!.As you|  59 4F 55 20 44 49 45 21 21 00 C1 53 20 59 4F 55
00004650  DF AC B3 B6 AF DF AB B7 BA DF BC A6 B3 B6 B1 BB  | slip the cylind|  20 53 4C 49 50 20 54 48 45 20 43 59 4C 49 4E 44
00004660  AD B6 BC BE B3 DF AD B0 BB DF B6 B1 AB B0 DF AB  |rical rod into t|  52 49 43 41 4C 20 52 4F 44 20 49 4E 54 4F 20 54
00004670  B7 BA B7 B0 B3 BA D3 DF A6 B0 AA DF B7 BA BE AD  |hehole, you hear|  48 45 48 4F 4C 45 2C 20 59 4F 55 20 48 45 41 52
00004680  DF BE DF BB B6 AC AB BE B1 AB DF B8 AD BE AB B6  | a distant grati|  20 41 20 44 49 53 54 41 4E 54 20 47 52 41 54 49
00004690  B1 B8 DF AC B0 AA B1 BB 72 B9 B0 B3 B3 B0 A8 BA  |ng sound.followe|  4E 47 20 53 4F 55 4E 44 8D 46 4F 4C 4C 4F 57 45
000046A0  BB DF BD A6 DF BE DF B3 B0 AA BB DF AB B7 AA B2  |d by a loud thum|  44 20 42 59 20 41 20 4C 4F 55 44 20 54 48 55 4D
000046B0  AF DE FF 2B B7 BA DF B7 B0 B3 BA DF AB B7 AD B0  |p!.The hole thro|  50 21 00 D4 48 45 20 48 4F 4C 45 20 54 48 52 4F
000046C0  AA B8 B7 DF A8 B7 B6 BC B7 DF A6 B0 AA DF BA B1  |ugh which you en|  55 47 48 20 57 48 49 43 48 20 59 4F 55 20 45 4E
000046D0  AB BA AD BA BB DF B7 BE AC 72 BB B6 AC BE AF AF  |tered has.disapp|  54 45 52 45 44 20 48 41 53 8D 44 49 53 41 50 50
000046E0  BA BE AD BA BB D1 DF 36 AB DF A8 BE AC DF B3 B6  |eared. It was li|  45 41 52 45 44 2E 20 C9 54 20 57 41 53 20 4C 49
000046F0  B4 BA B3 A6 DF B9 B6 B3 B3 BA BB DF BD A6 72 AB  |kely filled by.t|  4B 45 4C 59 20 46 49 4C 4C 45 44 20 42 59 8D 54
00004700  B7 BA DF B2 A6 AC AB BA AD B6 B0 AA AC DF BE B3  |he mysterious al|  48 45 20 4D 59 53 54 45 52 49 4F 55 53 20 41 4C
00004710  AB BE AD D1 72 72 36 AB DF AC BA BA B2 AC DF AB  |tar...It seems t|  54 41 52 2E 8D 8D C9 54 20 53 45 45 4D 53 20 54
00004720  B7 BE AB DF A6 B0 AA DF BE AD BA DF B7 BA AD BA  |hat you are here|  48 41 54 20 59 4F 55 20 41 52 45 20 48 45 52 45
00004730  DF AB B0 DF AC AB BE A6 DE DE DE 72 26 B0 AA DF  | to stay!!!.You |  20 54 4F 20 53 54 41 59 21 21 21 8D D9 4F 55 20
00004740  A8 B0 B1 BB BA AD DF A8 B7 A6 DF A6 B0 AA DF BB  |wonder why you d|  57 4F 4E 44 45 52 20 57 48 59 20 59 4F 55 20 44
00004750  BA BC B6 BB BA BB DF AB B0 DF B8 B0 DF B0 B1 72  |ecided to go on.|  45 43 49 44 45 44 20 54 4F 20 47 4F 20 4F 4E 8D
00004760  AB B7 B6 AC DF B5 B0 AA AD B1 BA A6 DF BE B1 A6  |this journey any|  54 48 49 53 20 4A 4F 55 52 4E 45 59 20 41 4E 59
00004770  A8 BE A6 DE C0 DE FF 3E AC DF A6 B0 AA DF AB B0  |way!?!.As you to|  57 41 59 21 3F 21 00 C1 53 20 59 4F 55 20 54 4F
00004780  AA BC B7 DF AB B7 BA DF BC BE B3 BA B1 BB BE AD  |uch the calendar|  55 43 48 20 54 48 45 20 43 41 4C 45 4E 44 41 52
00004790  D3 DF A6 B0 AA DF B1 B0 AB B6 BC BA 72 AB B7 BE  |, you notice.tha|  2C 20 59 4F 55 20 4E 4F 54 49 43 45 8D 54 48 41
000047A0  AB DF B6 AB DF AC BA BA B2 AC DF AB B0 DF BD BA  |t it seems to be|  54 20 49 54 20 53 45 45 4D 53 20 54 4F 20 42 45
000047B0  DF B2 B0 A9 BA BE BD B3 BA D1 FF 2B B7 BA DF BB  | moveable..The d|  20 4D 4F 56 45 41 42 4C 45 2E 00 D4 48 45 20 44
000047C0  B0 B0 AD DF B3 B0 B0 B4 AC DF B3 B6 B4 BA DF B6  |oor looks like i|  4F 4F 52 20 4C 4F 4F 4B 53 20 4C 49 4B 45 20 49
000047D0  AB DF B6 AC DF B2 BE BB BA DF B0 B9 DF A8 B0 B0  |t is made of woo|  54 20 49 53 20 4D 41 44 45 20 4F 46 20 57 4F 4F
000047E0  BB 72 A8 B6 AB B7 DF BE DF AC B2 BE B3 B3 DF AD  |d.with a small r|  44 8D 57 49 54 48 20 41 20 53 4D 41 4C 4C 20 52
000047F0  BA AF B3 B6 BC BE DF B0 B9 DF AB B7 BA DF 3E A5  |eplica of the Az|  45 50 4C 49 43 41 20 4F 46 20 54 48 45 20 C1 5A
00004800  AB BA BC 72 BC BE B3 BA B1 BB BE AD DF B6 B1 DF  |tec.calendar in |  54 45 43 8D 43 41 4C 45 4E 44 41 52 20 49 4E 20
00004810  B8 B0 B3 BB DF AC BA AB DF B6 B1 DF B6 AB AC DF  |gold set in its |  47 4F 4C 44 20 53 45 54 20 49 4E 20 49 54 53 20
00004820  BC BA B1 AB BA AD D1 72 72 2A AF B0 B1 DF BC B3  |center...Upon cl|  43 45 4E 54 45 52 2E 8D 8D D5 50 4F 4E 20 43 4C
00004830  B0 AC BA AD DF BA A7 BE B2 B6 B1 BE AB B6 B0 B1  |oser examination|  4F 53 45 52 20 45 58 41 4D 49 4E 41 54 49 4F 4E
00004840  D3 DF AB B7 BA DF BB B0 B0 AD 72 AD BA A9 BA BE  |, the door.revea|  2C 20 54 48 45 20 44 4F 4F 52 8D 52 45 56 45 41
00004850  B3 AC DF B6 AB AC DF AB AD AA BA DF B6 BB BA B1  |ls its true iden|  4C 53 20 49 54 53 20 54 52 55 45 20 49 44 45 4E
00004860  AB B6 AB A6 D1 DF 36 AB DF B6 AC DF B1 B0 AB 72  |tity. It is not.|  54 49 54 59 2E 20 C9 54 20 49 53 20 4E 4F 54 8D
00004870  B2 BE BB BA DF B0 B9 DF A8 B0 B0 BB DF BD AA AB  |made of wood but|  4D 41 44 45 20 4F 46 20 57 4F 4F 44 20 42 55 54
00004880  DF B0 B9 DF AC B0 B2 BA DF AC B2 B0 B0 AB B7 DF  | of some smooth |  20 4F 46 20 53 4F 4D 45 20 53 4D 4F 4F 54 48 20
00004890  B2 BA AB BE B3 B3 B6 BC 72 AC AA BD AC AB BE B1  |metallic.substan|  4D 45 54 41 4C 4C 49 43 8D 53 55 42 53 54 41 4E
000048A0  BC BA D1 FF 2B B7 BA DF BB B0 B0 AD DF AC AF B3  |ce..The door spl|  43 45 2E 00 D4 48 45 20 44 4F 4F 52 20 53 50 4C
000048B0  B6 AB AC DF B6 B1 AB B0 DF CC DF AB AD B6 BE B1  |its into 3 trian|  49 54 53 20 49 4E 54 4F 20 33 20 54 52 49 41 4E
000048C0  B8 AA B3 BE AD DF AF B6 BA BC BA AC BE B1 BB DF  |gular piecesand |  47 55 4C 41 52 20 50 49 45 43 45 53 41 4E 44 20
000048D0  BB B6 AC BE AF AF BA BE AD AC DF B6 B1 AB B0 DF  |disappears into |  44 49 53 41 50 50 45 41 52 53 20 49 4E 54 4F 20
000048E0  AB B7 BA DF AC AA AD AD B0 AA B1 BB B6 B1 B8 DF  |the surrounding |  54 48 45 20 53 55 52 52 4F 55 4E 44 49 4E 47 20
000048F0  A8 BE B3 B3 AD BA A9 BA BE B3 B6 B1 B8 DF BE DF  |wallrevealing a |  57 41 4C 4C 52 45 56 45 41 4C 49 4E 47 20 41 20
00004900  AF BE AC AC BE B8 BA A8 BE A6 D1 FF 36 AB D8 AC  |passageway..It's|  50 41 53 53 41 47 45 57 41 59 2E 00 C9 54 27 53
00004910  DF BE B3 AD BA BE BB A6 DF B0 B1 DE FF 2B B7 BA  | already on!.The|  20 41 4C 52 45 41 44 59 20 4F 4E 21 00 D4 48 45
00004920  DF B9 B3 BE AC B7 B3 B6 B8 B7 AB DF B6 AC DF B1  | flashlight is n|  20 46 4C 41 53 48 4C 49 47 48 54 20 49 53 20 4E
00004930  B0 A8 DF B0 B1 D1 FF 36 AB D8 AC DF BE B3 AD BA  |ow on..It's alre|  4F 57 20 4F 4E 2E 00 C9 54 27 53 20 41 4C 52 45
00004940  BE BB A6 DF B0 B9 B9 DE FF 2B B7 BA DF B9 B3 BE  |ady off!.The fla|  41 44 59 20 4F 46 46 21 00 D4 48 45 20 46 4C 41
00004950  AC B7 B3 B6 B8 B7 AB DF B6 AC DF B1 B0 A8 DF B0  |shlight is now o|  53 48 4C 49 47 48 54 20 49 53 20 4E 4F 57 20 4F
00004960  B9 B9 D1 FF 2B B7 BA DF B9 B3 BE AC B7 B3 B6 B8  |ff..The flashlig|  46 46 2E 00 D4 48 45 20 46 4C 41 53 48 4C 49 47
00004970  B7 AB DF B7 BE AC DF BB B6 B2 B2 BA BB DF AC B3  |ht has dimmed sl|  48 54 20 48 41 53 20 44 49 4D 4D 45 44 20 53 4C
00004980  B6 B8 B7 AB B3 A6 DE FF 2B B7 BA DF B9 B3 BE AC  |ightly!.The flas|  49 47 48 54 4C 59 21 00 D4 48 45 20 46 4C 41 53
00004990  B7 B3 B6 B8 B7 AB DF B7 BE AC DF BB B6 B2 B2 BA  |hlight has dimme|  48 4C 49 47 48 54 20 48 41 53 20 44 49 4D 4D 45
000049A0  BB DF BC B0 B1 AC B6 BB BA AD BE BD B3 A6 DE FF  |d considerably!.|  44 20 43 4F 4E 53 49 44 45 52 41 42 4C 59 21 00
000049B0  26 B0 AA DF BC BE B1 B1 B0 AB DF AB AA AD B1 DF  |You cannot turn |  D9 4F 55 20 43 41 4E 4E 4F 54 20 54 55 52 4E 20
000049C0  B0 B1 DF AB B7 BA DF B9 B3 BE AC B7 B3 B6 B8 B7  |on the flashligh|  4F 4E 20 54 48 45 20 46 4C 41 53 48 4C 49 47 48
000049D0  AB DE DF 2B B7 BA 72 BD BE AB AB BA AD B6 BA AC  |t! The.batteries|  54 21 20 D4 48 45 8D 42 41 54 54 45 52 49 45 53
000049E0  DF BE AD BA DF BB BA BE BB DE FF 36 DF B7 B0 AF  | are dead!.I hop|  20 41 52 45 20 44 45 41 44 21 00 C9 20 48 4F 50
000049F0  BA DF AB B7 BE AB DF A6 B0 AA DF BC BE B1 DF AC  |e that you can s|  45 20 54 48 41 54 20 59 4F 55 20 43 41 4E 20 53
00004A00  BA BA DF B6 B1 DF AB B7 BA DF BB BE AD B4 72 BD  |ee in the dark.b|  45 45 20 49 4E 20 54 48 45 20 44 41 52 4B 8D 42
00004A10  BA BC BE AA AC BA DF 36 DF BC BE B1 D8 AB DF BE  |ecause I can't a|  45 43 41 55 53 45 20 C9 20 43 41 4E 27 54 20 41
00004A20  B1 BB DF A6 B0 AA AD DF BD BE AB AB BA AD B6 BA  |nd your batterie|  4E 44 20 59 4F 55 52 20 42 41 54 54 45 52 49 45
00004A30  AC DF B5 AA AC AB 72 AD BE B1 DF B0 AA AB DF B0  |s just.ran out o|  53 20 4A 55 53 54 8D 52 41 4E 20 4F 55 54 20 4F
00004A40  B9 DF AF B0 A8 BA AD DE FF 3E AC DF A6 B0 AA DF  |f power!.As you |  46 20 50 4F 57 45 52 21 00 C1 53 20 59 4F 55 20
00004A50  A8 BE B3 B4 DF BE AD B0 AA B1 BB DF B6 B1 DF AB  |walk around in t|  57 41 4C 4B 20 41 52 4F 55 4E 44 20 49 4E 20 54
00004A60  B7 BA DF BB BE AD B4 D3 DF A6 B0 AA 72 AC AB AA  |he dark, you.stu|  48 45 20 44 41 52 4B 2C 20 59 4F 55 8D 53 54 55
00004A70  B2 BD B3 BA DF B6 B1 AB B0 DF BE DF B7 B0 B3 BA  |mble into a hole|  4D 42 4C 45 20 49 4E 54 4F 20 41 20 48 4F 4C 45
00004A80  DF B6 B1 DF AB B7 BA DF B9 B3 B0 B0 AD DF BE B1  | in the floor an|  20 49 4E 20 54 48 45 20 46 4C 4F 4F 52 20 41 4E
00004A90  BB 72 B9 BE B3 B3 DF BB B0 A8 B1 DF A8 B7 BE AB  |d.fall down what|  44 8D 46 41 4C 4C 20 44 4F 57 4E 20 57 48 41 54
00004AA0  DF AC BA BA B2 AC DF AB B0 DF BD BA DF BE DF BD  | seems to be a b|  20 53 45 45 4D 53 20 54 4F 20 42 45 20 41 20 42
00004AB0  B0 AB AB B0 B2 B3 BA AC AC 72 AF B6 AB DE 72 72  |ottomless.pit!..|  4F 54 54 4F 4D 4C 45 53 53 8D 50 49 54 21 8D 8D
00004AC0  26 B0 AA DF BB B6 BA DF B9 AD B0 B2 DF AB B7 BA  |You die from the|  D9 4F 55 20 44 49 45 20 46 52 4F 4D 20 54 48 45
00004AD0  DF B9 AD B6 B8 B7 AB DF B0 B9 DF B1 B0 AB DF B4  | fright of not k|  20 46 52 49 47 48 54 20 4F 46 20 4E 4F 54 20 4B
00004AE0  B1 B0 A8 B6 B1 B8 72 A8 B7 BA AD BA DF A6 B0 AA  |nowing.where you|  4E 4F 57 49 4E 47 8D 57 48 45 52 45 20 59 4F 55
00004AF0  DF BE AD BA DF BE B1 BB DF A8 B7 BE AB DF B6 AC  | are and what is|  20 41 52 45 20 41 4E 44 20 57 48 41 54 20 49 53
00004B00  DF B7 BE AF AF BA B1 B6 B1 B8 DF AB B0 72 A6 B0  | happening to.yo|  20 48 41 50 50 45 4E 49 4E 47 20 54 4F 8D 59 4F
00004B10  AA DE 72 72 2A B1 B9 B0 AD AB AA B1 BE AB BA B3  |u!..Unfortunatel|  55 21 8D 8D D5 4E 46 4F 52 54 55 4E 41 54 45 4C
00004B20  A6 D3 DF A6 B0 AA DF A8 B6 B3 B3 DF B1 B0 AB DF  |y, you will not |  59 2C 20 59 4F 55 20 57 49 4C 4C 20 4E 4F 54 20
00004B30  AC BA BA DF AB B7 BA 72 A8 B0 B1 BB BA AD B9 AA  |see the.wonderfu|  53 45 45 20 54 48 45 8D 57 4F 4E 44 45 52 46 55
00004B40  B3 DF B2 BE AD A9 BA B3 AC DF B0 B9 DF AB B7 BA  |l marvels of the|  4C 20 4D 41 52 56 45 4C 53 20 4F 46 20 54 48 45
00004B50  DF BE B1 BC B6 BA B1 AB DF 3E A5 AB BA BC AC D1  | ancient Aztecs.|  20 41 4E 43 49 45 4E 54 20 C1 5A 54 45 43 53 2E
00004B60  72 72 26 B0 AA DF A8 B6 B3 B3 DF B7 BE A9 BA DF  |..You will have |  8D 8D D9 4F 55 20 57 49 4C 4C 20 48 41 56 45 20
00004B70  AB B0 DF BB BA BE B3 DF A8 B6 AB B7 DF AB B7 BA  |to deal with the|  54 4F 20 44 45 41 4C 20 57 49 54 48 20 54 48 45
00004B80  72 B4 B1 B0 A8 B3 BA BB B8 BA DF AB B7 BE AB DF  |.knowledge that |  8D 4B 4E 4F 57 4C 45 44 47 45 20 54 48 41 54 20
00004B90  AC B0 B2 BA B0 B1 BA DF A8 B7 B0 DF A8 B6 B3 B3  |someone who will|  53 4F 4D 45 4F 4E 45 20 57 48 4F 20 57 49 4C 4C
00004BA0  DF BC B0 B2 BA 72 BE B9 AB BA AD DF A6 B0 AA DF  | come.after you |  20 43 4F 4D 45 8D 41 46 54 45 52 20 59 4F 55 20
00004BB0  A8 B6 B3 B3 DF AC BA BA DF A8 B7 BE AB DF A6 B0  |will see what yo|  57 49 4C 4C 20 53 45 45 20 57 48 41 54 20 59 4F
00004BC0  AA DF BC BE B1 DF B1 B0 A8 72 B1 B0 DF B3 B0 B1  |u can now.no lon|  55 20 43 41 4E 20 4E 4F 57 8D 4E 4F 20 4C 4F 4E
00004BD0  B8 BA AD DF AC BA BA D1 FF 26 B0 AA DF B2 AA AC  |ger see..You mus|  47 45 52 20 53 45 45 2E 00 D9 4F 55 20 4D 55 53
00004BE0  AB DF B7 BE A9 BA DF B9 BE B6 B3 BA BB DF B4 B6  |t have failed ki|  54 20 48 41 56 45 20 46 41 49 4C 45 44 20 4B 49
00004BF0  B1 BB BA AD B8 BE AD BB BA B1 DE DF 28 B7 B0 72  |ndergarden! Who.|  4E 44 45 52 47 41 52 44 45 4E 21 20 D7 48 4F 8D
00004C00  BA A9 BA AD DF B7 BA BE AD BB DF B0 B9 DF AF AA  |ever heard of pu|  45 56 45 52 20 48 45 41 52 44 20 4F 46 20 50 55
00004C10  AB AB B6 B1 B8 DF BE DF AC AE AA BE AD BA DF AC  |tting a square s|  54 54 49 4E 47 20 41 20 53 51 55 41 52 45 20 53
00004C20  AB B6 BC B4 DF B6 B1 72 BE DF AD B0 AA B1 BB DF  |tick in.a round |  54 49 43 4B 20 49 4E 8D 41 20 52 4F 55 4E 44 20
00004C30  B7 B0 B3 BA C0 FF 26 B0 AA DF B7 BA BE AD DF AB  |hole?.You hear t|  48 4F 4C 45 3F 00 D9 4F 55 20 48 45 41 52 20 54
00004C40  B7 BA DF AC AF BA BE AD DF AB B6 AF DF AB AA B2  |he spear tip tum|  48 45 20 53 50 45 41 52 20 54 49 50 20 54 55 4D
00004C50  BD B3 BA DF B6 B1 AC B6 BB BA DF AB B7 BA B7 B0  |ble inside theho|  42 4C 45 20 49 4E 53 49 44 45 20 54 48 45 48 4F
00004C60  B3 BA DF BE B3 B0 B1 B8 DF A8 B6 AB B7 DF A6 B0  |le along with yo|  4C 45 20 41 4C 4F 4E 47 20 57 49 54 48 20 59 4F
00004C70  AA AD DF B7 B0 AF BA AC D1 FF 2B B7 BA DF B1 BE  |ur hopes..The na|  55 52 20 48 4F 50 45 53 2E 00 D4 48 45 20 4E 41
00004C80  AB B6 A9 BA AC DF BD B0 A8 DF BB B0 A8 B1 DF BD  |tives bow down b|  54 49 56 45 53 20 42 4F 57 20 44 4F 57 4E 20 42
00004C90  BA B9 B0 AD BA DF A6 B0 AA DF BE B1 BB DF AF AD  |efore you and pr|  45 46 4F 52 45 20 59 4F 55 20 41 4E 44 20 50 52
00004CA0  BE A6 AB B0 DF AB B7 BA DF B8 B0 BB AC D1 FF 36  |ayto the gods..I|  41 59 54 4F 20 54 48 45 20 47 4F 44 53 2E 00 C9
00004CB0  B9 DF A6 B0 AA DF BC BE B1 B1 B0 AB DF AC BA BA  |f you cannot see|  46 20 59 4F 55 20 43 41 4E 4E 4F 54 20 53 45 45
00004CC0  DF BE B1 A6 AB B7 B6 B1 B8 D3 DF B7 B0 A8 DF BC  | anything, how c|  20 41 4E 59 54 48 49 4E 47 2C 20 48 4F 57 20 43
00004CD0  BE B1 DF A6 B0 AA 72 AF B6 BC B4 AA AF DF BE B1  |an you.pickup an|  41 4E 20 59 4F 55 8D 50 49 43 4B 55 50 20 41 4E
00004CE0  DF B0 BD B5 BA BC AB C0 FF 3E DF B1 B0 B1 D2 BB  | object?.A non-d|  20 4F 42 4A 45 43 54 3F 00 C1 20 4E 4F 4E 2D 44
00004CF0  BA AC BC AD B6 AF AB D3 DF BB B6 B2 B3 A6 DF B3  |escript, dimly l|  45 53 43 52 49 50 54 2C 20 44 49 4D 4C 59 20 4C
00004D00  B6 AB DF AD B0 B0 B2 D1 FF 2B B7 BA AD BA DF B6  |it room..There i|  49 54 20 52 4F 4F 4D 2E 00 D4 48 45 52 45 20 49
00004D10  AC DF BE DF A8 BA B6 AD BB D2 B3 B0 B0 B4 B6 B1  |s a weird-lookin|  53 20 41 20 57 45 49 52 44 2D 4C 4F 4F 4B 49 4E
00004D20  B8 DF BB B0 B0 AD DF B6 B1 DF AB B7 BA 72 A8 BE  |g door in the.wa|  47 20 44 4F 4F 52 20 49 4E 20 54 48 45 8D 57 41
00004D30  A6 DE FF 26 B0 AA DF B7 BA BE AD DF BE DF AC B0  |y!.You hear a so|  59 21 00 D9 4F 55 20 48 45 41 52 20 41 20 53 4F
00004D40  B9 AB DF AC A8 B6 AC B7 B6 B1 B8 DF AC B0 AA B1  |ft swishing soun|  46 54 20 53 57 49 53 48 49 4E 47 20 53 4F 55 4E
00004D50  BB DF BE AC DF AB B7 BA 72 A8 B0 B0 BB BA B1 D2  |d as the.wooden-|  44 20 41 53 20 54 48 45 8D 57 4F 4F 44 45 4E 2D
00004D60  B3 B6 B4 BA DF BB B0 B0 AD DF BC B3 B0 AC BA AC  |like door closes|  4C 49 4B 45 20 44 4F 4F 52 20 43 4C 4F 53 45 53
00004D70  DE FF 2B B7 BA DF AC B6 B8 B1 DF AC BE A6 AC C5  |!.The sign says:|  21 00 D4 48 45 20 53 49 47 4E 20 53 41 59 53 3A
00004D80  72 72 DF DF DF DF D5 D5 D5 DF 3E 32 3E 25 3A DF  |..    *** AMAZE |  8D 8D 20 20 20 20 2A 2A 2A 20 C1 CD C1 DA C5 20
00004D90  26 30 2A 2D 5F 39 2D 36 3A 31 3B 2C DF D5 D5 D5  |YOUR.FRIENDS ***|  D9 CF D5 D2 A0 C6 D2 C9 C5 CE C4 D3 20 2A 2A 2A
00004DA0  72 DF DF DF DF DF DF DF 39 36 31 3B DF 26 30 2A  |.       FIND YOU|  8D 20 20 20 20 20 20 20 C6 C9 CE C4 20 D9 CF D5
00004DB0  2D DF 28 3E 26 5F ED 30 2A 2B 6D DE DE DE DE FF  |R WAY..OUT.!!!!.|  D2 20 D7 C1 D9 A0 12 CF D5 D4 92 21 21 21 21 00
00004DC0  2B B7 BA DF AC B6 B8 B1 DF B6 AC DF A9 BA AD A6  |The sign is very|  D4 48 45 20 53 49 47 4E 20 49 53 20 56 45 52 59
00004DD0  DF B7 B6 B8 B7 DF BE B1 BB DF B0 AA AB DF B0 B9  | high and out of|  20 48 49 47 48 20 41 4E 44 20 4F 55 54 20 4F 46
00004DE0  DF A6 B0 AA AD 72 AD BA BE BC B7 DE FF 72 28 B7  | your.reach!..Wh|  20 59 4F 55 52 8D 52 45 41 43 48 21 00 8D D7 48
00004DF0  B6 B3 BA DF A6 B0 AA DF BE AD BA DF AC BA BE AD  |ile you are sear|  49 4C 45 20 59 4F 55 20 41 52 45 20 53 45 41 52
00004E00  BC B7 B6 B1 B8 DF AB B7 BA DF AD B0 B0 B2 D3 DF  |ching the room, |  43 48 49 4E 47 20 54 48 45 20 52 4F 4F 4D 2C 20
00004E10  AB B7 BA 72 B9 B3 B0 B0 AD DF AC BA BA B2 AC DF  |the.floor seems |  54 48 45 8D 46 4C 4F 4F 52 20 53 45 45 4D 53 20
00004E20  AB B0 DF B2 B0 A9 BA DF B0 AA AB DF B0 B9 DF AB  |to move out of t|  54 4F 20 4D 4F 56 45 20 4F 55 54 20 4F 46 20 54
00004E30  B7 BA DF A8 BE A6 DF BE B1 BB 72 A6 B0 AA DF B9  |he way and.you f|  48 45 20 57 41 59 20 41 4E 44 8D 59 4F 55 20 46
00004E40  BE B3 B3 DF B6 B1 AB B0 DF BE DF B7 B0 B3 BA DF  |all into a hole |  41 4C 4C 20 49 4E 54 4F 20 41 20 48 4F 4C 45 20
00004E50  AB B7 BE AB DF B7 BE AC DF B9 B0 AD B2 BA BB DF  |that has formed |  54 48 41 54 20 48 41 53 20 46 4F 52 4D 45 44 20
00004E60  B6 B1 72 AB B7 BA DF B9 B3 B0 B0 AD D1 72 72 2B  |in.the floor...T|  49 4E 8D 54 48 45 20 46 4C 4F 4F 52 2E 8D 8D D4
00004E70  B7 BA AD BA DF B6 AC DF AB B0 DF BD BA DF B1 B0  |here is to be no|  48 45 52 45 20 49 53 20 54 4F 20 42 45 20 4E 4F
00004E80  DF AC BE B3 A9 BE AB B6 B0 B1 DF B9 B0 AD DF A6  | salvation for y|  20 53 41 4C 56 41 54 49 4F 4E 20 46 4F 52 20 59
00004E90  B0 AA DF B7 BE A9 BA B9 BE B3 B3 BA B1 DF B6 B1  |ou havefallen in|  4F 55 20 48 41 56 45 46 41 4C 4C 45 4E 20 49 4E
00004EA0  AB B0 DF BE DF BD B0 AB AB B0 B2 B3 BA AC AC DF  |to a bottomless |  54 4F 20 41 20 42 4F 54 54 4F 4D 4C 45 53 53 20
00004EB0  AF B6 AB DF A8 B7 BA AD BA DF A6 B0 AA 72 A8 B6  |pit where you.wi|  50 49 54 20 57 48 45 52 45 20 59 4F 55 8D 57 49
00004EC0  B3 B3 DF B9 BE B3 B3 DF AA B1 AB B6 B3 DF A6 B0  |ll fall until yo|  4C 4C 20 46 41 4C 4C 20 55 4E 54 49 4C 20 59 4F
00004ED0  AA DF BB B6 BA DF B0 B9 DF BD B0 AD BA BB B0 B2  |u die of boredom|  55 20 44 49 45 20 4F 46 20 42 4F 52 45 44 4F 4D
00004EE0  D1 FF 3C B3 B0 AC BA AD DF BA A7 BE B2 B6 B1 BE  |..Closer examina|  2E 00 C3 4C 4F 53 45 52 20 45 58 41 4D 49 4E 41
00004EF0  AB B6 B0 B1 DF B0 B9 DF AB B7 BA DF AD B0 BC B4  |tion of the rock|  54 49 4F 4E 20 4F 46 20 54 48 45 20 52 4F 43 4B
00004F00  DF B9 BE BC BA 72 AD BA A9 BA BE B3 AC DF AB B7  | face.reveals th|  20 46 41 43 45 8D 52 45 56 45 41 4C 53 20 54 48
00004F10  BE AB DF AB B7 BA DF AD B0 BC B4 DF A8 BE AC DF  |at the rock was |  41 54 20 54 48 45 20 52 4F 43 4B 20 57 41 53 20
00004F20  BE AB DF B0 B1 BA DF AB B6 B2 BA 72 AC BC B0 AD  |at one time.scor|  41 54 20 4F 4E 45 20 54 49 4D 45 8D 53 43 4F 52
00004F30  BC B7 BA BB DF BD A6 DF AC BA BE AD B6 B1 B8 DF  |ched by searing |  43 48 45 44 20 42 59 20 53 45 41 52 49 4E 47 20
00004F40  B7 BA BE AB DE FF 3E AC DF A6 B0 AA DF B3 B0 B0  |heat!.As you loo|  48 45 41 54 21 00 C1 53 20 59 4F 55 20 4C 4F 4F
00004F50  B4 DF BE AB DF AB B7 BA DF A8 BE B3 B3 DF BE AB  |k at the wall at|  4B 20 41 54 20 54 48 45 20 57 41 4C 4C 20 41 54
00004F60  DF BE DF BC BA AD AB BE B6 B1 72 BE B1 B8 B3 BA  | a certain.angle|  20 41 20 43 45 52 54 41 49 4E 8D 41 4E 47 4C 45
00004F70  D3 DF A6 B0 AA DF AC BA BA DF BA AB BC B7 BA BB  |, you see etched|  2C 20 59 4F 55 20 53 45 45 20 45 54 43 48 45 44
00004F80  DF B6 B1 AB B0 DF AB B7 BA DF B2 BA AB BE B3 D3  | into the metal,|  20 49 4E 54 4F 20 54 48 45 20 4D 45 54 41 4C 2C
00004F90  72 BD A6 DF AC B0 B2 BA DF B4 B6 B1 BB DF B0 B9  |.by some kind of|  8D 42 59 20 53 4F 4D 45 20 4B 49 4E 44 20 4F 46
00004FA0  DF BE BC B6 BB D3 DF AB B7 BA DF B9 B0 B3 B3 B0  | acid, the follo|  20 41 43 49 44 2C 20 54 48 45 20 46 4F 4C 4C 4F
00004FB0  A8 B6 B1 B8 C5 72 DF DF DF DF DF DF DF DF DF DF  |wing:.          |  57 49 4E 47 3A 8D 20 20 20 20 20 20 20 20 20 20
00004FC0  DF DF CD D7 31 3A 2C 28 D6 2A 3B 72 36 DF B1 BA  |  2(NESW)UD.I ne|  20 20 32 28 CE C5 D3 D7 29 D5 C4 8D C9 20 4E 45
00004FD0  A9 BA AD DF AB B0 B0 B4 DF BC B7 BA B2 B6 AC AB  |ver took chemist|  56 45 52 20 54 4F 4F 4B 20 43 48 45 4D 49 53 54
00004FE0  AD A6 D3 DF BD AA AB DF B2 BE A6 BD BA DF A6 B0  |ry, but maybe yo|  52 59 2C 20 42 55 54 20 4D 41 59 42 45 20 59 4F
00004FF0  AA 72 B4 B1 B0 A8 DF A8 B7 BE AB DF AB B7 B6 AC  |u.know what this|  55 8D 4B 4E 4F 57 20 57 48 41 54 20 54 48 49 53
00005000  DF B6 AC DE FF 39 AD B0 B2 DF AB B7 BA DF AF BE  | is!.From the pa|  20 49 53 21 00 C6 52 4F 4D 20 54 48 45 20 50 41
00005010  AC AC BE B8 BA DF AB B7 BE AB DF A6 B0 AA DF B3  |ssage that you l|  53 53 41 47 45 20 54 48 41 54 20 59 4F 55 20 4C
00005020  BA B9 AB D3 DF A6 B0 AA DF B7 BA BE AD 72 BE DF  |eft, you hear.a |  45 46 54 2C 20 59 4F 55 20 48 45 41 52 8D 41 20
00005030  B8 AD B6 B1 BB B6 B1 B8 DF AC B0 AA B1 BB DF BE  |grinding sound a|  47 52 49 4E 44 49 4E 47 20 53 4F 55 4E 44 20 41
00005040  B1 BB DF BE DF AC B7 B0 AD AB DF BC B3 BE AF D1  |nd a short clap.|  4E 44 20 41 20 53 48 4F 52 54 20 43 4C 41 50 2E
00005050  DF 2B B7 BA 72 AF BE AC AC BE B8 BA DF B6 AC DF  | The.passage is |  20 D4 48 45 8D 50 41 53 53 41 47 45 20 49 53 20
00005060  B1 B0 A8 DF AC BA BE B3 BA BB DF BD A6 DF BE DF  |now sealed by a |  4E 4F 57 20 53 45 41 4C 45 44 20 42 59 20 41 20
00005070  B3 BE AD B8 BA DF AD B0 AA B1 BB 72 AC B3 BE BD  |large round.slab|  4C 41 52 47 45 20 52 4F 55 4E 44 8D 53 4C 41 42
00005080  DF B0 B9 DF AC AB B0 B1 BA D1 FF 2B B7 BA DF AC  | of stone..The s|  20 4F 46 20 53 54 4F 4E 45 2E 00 D4 48 45 20 53
00005090  B4 BA B3 BA AB B0 B1 DF BB B6 AC B6 B1 AB BA B8  |keleton disinteg|  4B 45 4C 45 54 4F 4E 20 44 49 53 49 4E 54 45 47
000050A0  AD BE AB BA AC DF AB B0 DF BB AA AC AB DF BE B1  |rates to dust an|  52 41 54 45 53 20 54 4F 20 44 55 53 54 20 41 4E
000050B0  BB 72 AB B7 BA DF BC A6 B3 B6 B1 BB AD B6 BC BE  |d.the cylindrica|  44 8D 54 48 45 20 43 59 4C 49 4E 44 52 49 43 41
000050C0  B3 DF AD B0 BB DF A9 BE B1 B6 AC B7 BA AC D1 FF  |l rod vanishes..|  4C 20 52 4F 44 20 56 41 4E 49 53 48 45 53 2E 00
000050D0  2B B7 BA DF AC B4 BA B3 BA AB B0 B1 DF BB B6 AC  |The skeleton dis|  D4 48 45 20 53 4B 45 4C 45 54 4F 4E 20 44 49 53
000050E0  B6 B1 AB BA B8 AD BE AB BA AC DF AB B0 DF BB AA  |integrates to du|  49 4E 54 45 47 52 41 54 45 53 20 54 4F 20 44 55
000050F0  AC AB D1 FF 3E AC DF A6 B0 AA DF AD BA BE BC B7  |st..As you reach|  53 54 2E 00 C1 53 20 59 4F 55 20 52 45 41 43 48
00005100  DF B9 B0 AD DF AB B7 BA DF AD AA BD B6 BA AC D3  | for the rubies,|  20 46 4F 52 20 54 48 45 20 52 55 42 49 45 53 2C
00005110  DF AB B7 BA DF BC AD B0 A8 BB 72 BD BA BC B0 B2  | the crowd.becom|  20 54 48 45 20 43 52 4F 57 44 8D 42 45 43 4F 4D
00005120  BA AC DF B1 B0 B6 AC B6 BA AD DF BE B1 BB DF BC  |es noisier and c|  45 53 20 4E 4F 49 53 49 45 52 20 41 4E 44 20 43
00005130  B0 B2 BA AC DF BC B3 B0 AC BA AD D1 DF DF 2B B7  |omes closer.  Th|  4F 4D 45 53 20 43 4C 4F 53 45 52 2E 20 20 D4 48
00005140  BA B6 AD BA A6 BA AC DF BE AD BA DF B9 B6 B3 B3  |eireyes are fill|  45 49 52 45 59 45 53 20 41 52 45 20 46 49 4C 4C
00005150  BA BB DF A8 B6 AB B7 DF AD BE B8 BA D1 FF 3E AC  |ed with rage..As|  45 44 20 57 49 54 48 20 52 41 47 45 2E 00 C1 53
00005160  DF A6 B0 AA DF BA A7 BE B2 B6 B1 BA DF AB B7 BA  | you examine the|  20 59 4F 55 20 45 58 41 4D 49 4E 45 20 54 48 45
00005170  DF A8 BE B3 B3 D3 DF A6 B0 AA DF B1 B0 AB B6 BC  | wall, you notic|  20 57 41 4C 4C 2C 20 59 4F 55 20 4E 4F 54 49 43
00005180  BA DF AB B7 BE AB AB B7 BA DF AC B7 BE BB B0 A8  |e thatthe shadow|  45 20 54 48 41 54 54 48 45 20 53 48 41 44 4F 57
00005190  DF B6 AC DF BE BC AB AA BE B3 B3 A6 DF BE B1 DF  | is actually an |  20 49 53 20 41 43 54 55 41 4C 4C 59 20 41 4E 20
000051A0  BA A7 B6 AB D1 FF 2B B7 BA DF AB B0 B1 DF B0 B9  |exit..The ton of|  45 58 49 54 2E 00 D4 48 45 20 54 4F 4E 20 4F 46
000051B0  DF BD AD B6 BC B4 AC DF BB B6 AC BE AF AF BA BE  | bricks disappea|  20 42 52 49 43 4B 53 20 44 49 53 41 50 50 45 41
000051C0  AD AC DF BE AC DF A6 B0 AA 72 AD BA BE BC B7 DF  |rs as you.reach |  52 53 20 41 53 20 59 4F 55 8D 52 45 41 43 48 20
000051D0  B9 B0 AD DF B6 AB D1 DF 2B B7 B0 AA B8 B7 AB AC  |for it. Thoughts|  46 4F 52 20 49 54 2E 20 D4 48 4F 55 47 48 54 53
000051E0  DF B5 AA AC AB DF BB B0 B1 D8 AB DF B3 BE AC AB  | just don't last|  20 4A 55 53 54 20 44 4F 4E 27 54 20 4C 41 53 54
000051F0  72 BE AC DF B3 B0 B1 B8 DF BE AC DF AB B7 BA A6  |.as long as they|  8D 41 53 20 4C 4F 4E 47 20 41 53 20 54 48 45 59
00005200  DF AA AC BA BB DF AB B0 D1 FF 2B B7 BA DF B8 B3  | used to..The gl|  20 55 53 45 44 20 54 4F 2E 00 D4 48 45 20 47 4C
00005210  BE AC AC DF BD BA BE BB DF B6 AC DF BB BE AD B4  |ass bead is dark|  41 53 53 20 42 45 41 44 20 49 53 20 44 41 52 4B
00005220  D1 FF 2B B7 BA DF B8 B3 BE AC AC DF BD BA BE BB  |..The glass bead|  2E 00 D4 48 45 20 47 4C 41 53 53 20 42 45 41 44
00005230  DF B6 AC DF B3 B6 AB D1 FF 3C B3 B6 BC B4 D1 FF  | is lit..Click..|  20 49 53 20 4C 49 54 2E 00 C3 4C 49 43 4B 2E 00
00005240  26 B0 AA DF AC BA BA DF BE B1 DF BA BA AD A6 DF  |You see an eery |  D9 4F 55 20 53 45 45 20 41 4E 20 45 45 52 59 20
00005250  AD BA BB DF B8 B3 B0 A8 DF B9 B6 B3 B3 DF AB B7  |red glow fill th|  52 45 44 20 47 4C 4F 57 20 46 49 4C 4C 20 54 48
00005260  BA 72 B1 B0 AD AB B7 BA AD B1 DF AF BE AC AC BE  |e.northern passa|  45 8D 4E 4F 52 54 48 45 52 4E 20 50 41 53 53 41
00005270  B8 BA A8 BE A6 DF BE B1 BB DF B7 BA BE AD DF BE  |geway and hear a|  47 45 57 41 59 20 41 4E 44 20 48 45 41 52 20 41
00005280  DF B3 B0 A8 72 AD AA B2 BD B3 BA DE DF 30 BD A9  | low.rumble! Obv|  20 4C 4F 57 8D 52 55 4D 42 4C 45 21 20 CF 42 56
00005290  B6 B0 AA AC B3 A6 D3 DF AC B0 B2 BA AB B7 B6 B1  |iously, somethin|  49 4F 55 53 4C 59 2C 20 53 4F 4D 45 54 48 49 4E
000052A0  B8 DF AC AB AD BE B1 B8 BA 72 B6 AC DF B7 BE AF  |g strange.is hap|  47 20 53 54 52 41 4E 47 45 8D 49 53 20 48 41 50
000052B0  AF BA B1 B6 B1 B8 DF B0 AA AB DF AB B7 BA AD BA  |pening out there|  50 45 4E 49 4E 47 20 4F 55 54 20 54 48 45 52 45
000052C0  D1 FF 2B B7 BA DF AC AF BE BC BA AC AA B6 AB DF  |..The spacesuit |  2E 00 D4 48 45 20 53 50 41 43 45 53 55 49 54 20
000052D0  B3 B0 B0 B4 AC DF B0 B3 BB D3 DF BB B6 AD AB A6  |looks old, dirty|  4C 4F 4F 4B 53 20 4F 4C 44 2C 20 44 49 52 54 59
000052E0  DF BE B1 BB 72 AD AA AC AB BA BB D1 FF 2B B7 BA  | and.rusted..The|  20 41 4E 44 8D 52 55 53 54 45 44 2E 00 D4 48 45
000052F0  DF AC AF BE BC BA AC AA B6 AB DF B3 B0 B0 B4 AC  | spacesuit looks|  20 53 50 41 43 45 53 55 49 54 20 4C 4F 4F 4B 53
00005300  DF B1 BA A8 DF BE B1 BB DF BC B3 BA BE B1 D1 FF  | new and clean..|  20 4E 45 57 20 41 4E 44 20 43 4C 45 41 4E 2E 00
00005310  2B B7 BA AD BA DF B6 AC DF BE B1 DF B6 B1 AC B6  |There is an insi|  D4 48 45 52 45 20 49 53 20 41 4E 20 49 4E 53 49
00005320  B8 B1 B6 BE DF B0 B1 DF B0 B1 BA DF BE AD B2 DF  |gnia on one arm |  47 4E 49 41 20 4F 4E 20 4F 4E 45 20 41 52 4D 20
00005330  B0 B9 DF AB B7 BA 72 AC AF BE BC BA AC AA B6 AB  |of the.spacesuit|  4F 46 20 54 48 45 8D 53 50 41 43 45 53 55 49 54
00005340  DF AB B7 BE AB DF B3 B0 B0 B4 AC DF B3 B6 B4 BA  | that looks like|  20 54 48 41 54 20 4C 4F 4F 4B 53 20 4C 49 4B 45
00005350  DF AB B7 BA DF 3E A5 AB BA BC 72 BC BE B3 BA B1  | the Aztec.calen|  20 54 48 45 20 C1 5A 54 45 43 8D 43 41 4C 45 4E
00005360  BB BE AD D1 FF 2B B7 BA DF AC AF BE BC BA AC AA  |dar..The spacesu|  44 41 52 2E 00 D4 48 45 20 53 50 41 43 45 53 55
00005370  B6 AB DF B6 AC DF B1 B0 A8 DF B3 A6 B6 B1 B8 DF  |it is now lying |  49 54 20 49 53 20 4E 4F 57 20 4C 59 49 4E 47 20
00005380  B0 B1 72 AB B7 BA DF BD BA BE AA AB B6 B9 AA B3  |on.the beautiful|  4F 4E 8D 54 48 45 20 42 45 41 55 54 49 46 55 4C
00005390  DF BE B3 AB BE AD D1 FF 31 B0 AB B7 B6 B1 B8 DF  | altar..Nothing |  20 41 4C 54 41 52 2E 00 CE 4F 54 48 49 4E 47 20
000053A0  B7 BE AF AF BA B1 AC D1 FF 2B B7 BA DF A9 BA AD  |happens..The ver|  48 41 50 50 45 4E 53 2E 00 D4 48 45 20 56 45 52
000053B0  A6 DF B0 BD AC BC AA AD BA DF B3 BE B1 B8 AA BE  |y obscure langua|  59 20 4F 42 53 43 55 52 45 20 4C 41 4E 47 55 41
000053C0  B8 BA DF B0 B1 DF AB B7 BA DF B3 BE BD BA B3 AC  |ge on the labels|  47 45 20 4F 4E 20 54 48 45 20 4C 41 42 45 4C 53
000053D0  72 B6 AC DF A9 BA AD A6 DF BB B6 B9 B9 B6 BC AA  |.is very difficu|  8D 49 53 20 56 45 52 59 20 44 49 46 46 49 43 55
000053E0  B3 AB DF B9 B0 AD DF A6 B0 AA DF AB B0 DF AB AD  |lt for you to tr|  4C 54 20 46 4F 52 20 59 4F 55 20 54 4F 20 54 52
000053F0  BE B1 AC B3 BE AB BA 72 BD AA AB DF AB B7 BA DF  |anslate.but the |  41 4E 53 4C 41 54 45 8D 42 55 54 20 54 48 45 20
00005400  B3 BE BD BA B3 AC DF AD B0 AA B8 B7 B3 A6 DF AB  |labels roughly t|  4C 41 42 45 4C 53 20 52 4F 55 47 48 4C 59 20 54
00005410  AD BE B1 AC B3 BE AB BA DF AB B0 DF AB B7 BA 72  |ranslate to the.|  52 41 4E 53 4C 41 54 45 20 54 4F 20 54 48 45 8D
00005420  B9 B0 B3 B3 B0 A8 B6 B1 B8 C5 72 DF 31 3A DF BC  |following:. NE c|  46 4F 4C 4C 4F 57 49 4E 47 3A 8D 20 CE C5 20 43
00005430  B0 AD B1 BA AD DF D2 DF AB B7 BA DF D8 30 3D 2C  |orner - the 'OBS|  4F 52 4E 45 52 20 2D 20 54 48 45 20 27 CF C2 D3
00005440  3A 2D 29 3E 2B 36 30 31 D8 DF B2 BE BC B7 B6 B1  |ERVATION' machin|  C5 D2 D6 C1 D4 C9 CF CE 27 20 4D 41 43 48 49 4E
00005450  BA 72 DF 2C 3A DF BC B0 AD B1 BA AD DF D2 DF AB  |e. SE corner - t|  45 8D 20 D3 C5 20 43 4F 52 4E 45 52 20 2D 20 54
00005460  B7 BA DF D8 29 3A 37 36 3C 33 3A D8 DF B2 BE BC  |he 'VEHICLE' mac|  48 45 20 27 D6 C5 C8 C9 C3 CC C5 27 20 4D 41 43
00005470  B7 B6 B1 BA 72 DF 2C 28 DF BC B0 AD B1 BA AD DF  |hine. SW corner |  48 49 4E 45 8D 20 D3 D7 20 43 4F 52 4E 45 52 20
00005480  D2 DF AB B7 BA DF D8 2F 2D 3A 2F 3E 2D 3E 2B 36  |- the 'PREPARATI|  2D 20 54 48 45 20 27 D0 D2 C5 D0 C1 D2 C1 D4 C9
00005490  30 31 D8 DF B2 BE BC B7 B6 B1 BA 72 DF 2C 3A DF  |ON' machine. SE |  CF CE 27 20 4D 41 43 48 49 4E 45 8D 20 D3 C5 20
000054A0  BC B0 AD B1 BA AD DF D2 DF AB B7 BA DF D8 3C 30  |corner - the 'CO|  43 4F 52 4E 45 52 20 2D 20 54 48 45 20 27 C3 CF
000054B0  31 3B 36 2B 36 30 31 36 31 38 D8 DF B2 BE BC B7  |NDITIONING' mach|  CE C4 C9 D4 C9 CF CE C9 CE C7 27 20 4D 41 43 48
000054C0  B6 B1 BA D1 FF 2B B0 AA BC B7 B6 B1 B8 DF AB B7  |ine..Touching th|  49 4E 45 2E 00 D4 4F 55 43 48 49 4E 47 20 54 48
000054D0  BA DF B2 BE BC B7 B6 B1 BA AC DF BB B0 BA AC DF  |e machines does |  45 20 4D 41 43 48 49 4E 45 53 20 44 4F 45 53 20
000054E0  B1 B0 AB 72 BE BC BC B0 B2 AF B3 B6 AC B7 DF BE  |not.accomplish a|  4E 4F 54 8D 41 43 43 4F 4D 50 4C 49 53 48 20 41
000054F0  B1 A6 AB B7 B6 B1 B8 DE FF 3E B3 B3 DF B0 B9 DF  |nything!.All of |  4E 59 54 48 49 4E 47 21 00 C1 4C 4C 20 4F 46 20
00005500  AB B7 BA DF B2 BE BC B7 B6 B1 BA AC DF B3 B0 B0  |the machines loo|  54 48 45 20 4D 41 43 48 49 4E 45 53 20 4C 4F 4F
00005510  B4 DF BA A7 BE BC AB B3 A6 DF AB B7 BA 72 AC BE  |k exactly the.sa|  4B 20 45 58 41 43 54 4C 59 20 54 48 45 8D 53 41
00005520  B2 BA D1 DF DF 2B B7 BA DF BE B3 B6 BA B1 AC DF  |me.  The aliens |  4D 45 2E 20 20 D4 48 45 20 41 4C 49 45 4E 53 20
00005530  B2 AA AC AB DF B7 BE A9 BA DF AC AA BC BC BA BA  |must have succee|  4D 55 53 54 20 48 41 56 45 20 53 55 43 43 45 45
00005540  BB BA BB DF B6 B1 BC AD BA BE AB B6 B1 B8 DF BE  |ded increating a|  44 45 44 20 49 4E 43 52 45 41 54 49 4E 47 20 41
00005550  DF AA B1 B6 A9 BA AD AC BE B3 DF B2 BE BC B7 B6  | universal machi|  20 55 4E 49 56 45 52 53 41 4C 20 4D 41 43 48 49
00005560  B1 BA DF AB B7 BE AB DF BC BE B1 DF BD BA BE BB  |ne that can bead|  4E 45 20 54 48 41 54 20 43 41 4E 20 42 45 41 44
00005570  BE AF AB BA BB DF AB B0 DF BE B1 A6 DF BE AF AF  |apted to any app|  41 50 54 45 44 20 54 4F 20 41 4E 59 20 41 50 50
00005580  B3 B6 BC BE AB B6 B0 B1 DE 72 72 2B B7 BA AD BA  |lication!..There|  4C 49 43 41 54 49 4F 4E 21 8D 8D D4 48 45 52 45
00005590  DF AC BA BA B2 AC DF AB B0 DF BD BA DF BE DF AC  | seems to be a s|  20 53 45 45 4D 53 20 54 4F 20 42 45 20 41 20 53
000055A0  B2 BE B3 B3 DF BC BA B1 AB AD BE B3 DF B9 AA AC  |mall central fus|  4D 41 4C 4C 20 43 45 4E 54 52 41 4C 20 46 55 53
000055B0  B6 B0 B1 AD BA BE BC AB B0 AD DF B6 B1 DF AB B7  |ionreactor in th|  49 4F 4E 52 45 41 43 54 4F 52 20 49 4E 20 54 48
000055C0  BA DF BC BA B1 AB BA AD DF B0 B9 DF AB B7 BA DF  |e center of the |  45 20 43 45 4E 54 45 52 20 4F 46 20 54 48 45 20
000055D0  BE AF AF BE AD BE AB AA AC 72 BE B1 BB DF BE DF  |apparatus.and a |  41 50 50 41 52 41 54 55 53 8D 41 4E 44 20 41 20
000055E0  AF B3 BE AC B2 BE DF BA A7 BC B7 BE B1 B8 BA AD  |plasma exchanger|  50 4C 41 53 4D 41 20 45 58 43 48 41 4E 47 45 52
000055F0  D1 DF 29 BE AD B6 B0 AA AC DF AC B6 B3 A9 BA AD  |. Various silver|  2E 20 D6 41 52 49 4F 55 53 20 53 49 4C 56 45 52
00005600  72 BC BE BD B3 BA AC DF BE B1 BB DF B2 B6 B1 AA  |.cables and minu|  8D 43 41 42 4C 45 53 20 41 4E 44 20 4D 49 4E 55
00005610  AB BA DF B8 B0 B3 BB DF AF B6 AF BA AC DF BE AB  |te gold pipes at|  54 45 20 47 4F 4C 44 20 50 49 50 45 53 20 41 54
00005620  AB BE BC B7 72 B7 BA AD BA DF BE B1 BB DF AB B7  |tach.here and th|  54 41 43 48 8D 48 45 52 45 20 41 4E 44 20 54 48
00005630  BA AD BA D1 DF 2B B7 BA AD BA DF B6 AC DF BE BD  |ere. There is ab|  45 52 45 2E 20 D4 48 45 52 45 20 49 53 20 41 42
00005640  AC B0 B3 AA AB BA B3 A6 DF B1 B0 72 B7 BA BE AB  |solutely no.heat|  53 4F 4C 55 54 45 4C 59 20 4E 4F 8D 48 45 41 54
00005650  DF BD BA B6 B1 B8 DF B8 BA B1 BA AD BE AB BA BB  | being generated|  20 42 45 49 4E 47 20 47 45 4E 45 52 41 54 45 44
00005660  D1 DF 2B B7 BA DF BA A7 BC B7 BE B1 B8 BA AD 72  |. The exchanger.|  2E 20 D4 48 45 20 45 58 43 48 41 4E 47 45 52 8D
00005670  AC BA BA B2 AC DF AB B0 DF BD BA DF BC B0 B1 A9  |seems to be conv|  53 45 45 4D 53 20 54 4F 20 42 45 20 43 4F 4E 56
00005680  BA AD AB B6 B1 B8 DF AB B7 BA DF B9 AA AC B6 B0  |erting the fusio|  45 52 54 49 4E 47 20 54 48 45 20 46 55 53 49 4F
00005690  B1 72 AD BA BE BC AB B6 B0 B1 AC DF B6 B1 AB B0  |n.reactions into|  4E 8D 52 45 41 43 54 49 4F 4E 53 20 49 4E 54 4F
000056A0  DF BE B1 B0 AB B7 BA AD DF B9 B0 AD B2 DF B0 B9  | another form of|  20 41 4E 4F 54 48 45 52 20 46 4F 52 4D 20 4F 46
000056B0  DF BA B1 BA AD B8 A6 D1 FF 36 B1 DF AB B7 BA DF  | energy..In the |  20 45 4E 45 52 47 59 2E 00 C9 4E 20 54 48 45 20
000056C0  BB BE AD B4 B1 BA AC AC D3 DF A6 B0 AA DF AC BA  |darkness, you se|  44 41 52 4B 4E 45 53 53 2C 20 59 4F 55 20 53 45
000056D0  BA DF BE DF BC BE AD A9 BA BB DF B3 BA AB AB BA  |e a carved lette|  45 20 41 20 43 41 52 56 45 44 20 4C 45 54 54 45
000056E0  AD D8 2F D8 DF B8 B3 B0 A8 B6 B1 B8 DF B0 B1 DF  |r'P' glowing on |  52 27 D0 27 20 47 4C 4F 57 49 4E 47 20 4F 4E 20
000056F0  AB B7 BA DF AC AB B6 BC B4 DE FF 2B B7 BA DF BD  |the stick!.The b|  54 48 45 20 53 54 49 43 4B 21 00 D4 48 45 20 42
00005700  AA AB AB B0 B1 DF B6 AC DF B1 B0 DF B3 B0 B1 B8  |utton is no long|  55 54 54 4F 4E 20 49 53 20 4E 4F 20 4C 4F 4E 47
00005710  BA AD DF B8 B3 B0 A8 B6 B1 B8 D1 FF 2B B7 BA DF  |er glowing..The |  45 52 20 47 4C 4F 57 49 4E 47 2E 00 D4 48 45 20
00005720  BD AA AB AB B0 B1 DF B6 AC DF B1 B0 A8 DF B8 B3  |button is now gl|  42 55 54 54 4F 4E 20 49 53 20 4E 4F 57 20 47 4C
00005730  B0 A8 B6 B1 B8 D1 FF 2B B7 BA DF 2F AD BA AF BE  |owing..The Prepa|  4F 57 49 4E 47 2E 00 D4 48 45 20 D0 52 45 50 41
00005740  AD BE AB B6 B0 B1 DF BD AA AB AB B0 B1 DF B6 AC  |ration button is|  52 41 54 49 4F 4E 20 42 55 54 54 4F 4E 20 49 53
00005750  DF B8 B3 B0 A8 B6 B1 B8 D1 FF 2B B7 BA DF 3C B0  | glowing..The Co|  20 47 4C 4F 57 49 4E 47 2E 00 D4 48 45 20 C3 4F
00005760  B1 BB B6 AB B6 B0 B1 B6 B1 B8 DF BD AA AB AB B0  |nditioning butto|  4E 44 49 54 49 4F 4E 49 4E 47 20 42 55 54 54 4F
00005770  B1 DF B6 AC DF B8 B3 B0 A8 B6 B1 B8 D1 FF 2B B7  |n is glowing..Th|  4E 20 49 53 20 47 4C 4F 57 49 4E 47 2E 00 D4 48
00005780  BA DF 29 BA B7 B6 BC B3 BA DF BD AA AB AB B0 B1  |e Vehicle button|  45 20 D6 45 48 49 43 4C 45 20 42 55 54 54 4F 4E
00005790  DF B6 AC DF B8 B3 B0 A8 B6 B1 B8 D1 FF 2B B7 BA  | is glowing..The|  20 49 53 20 47 4C 4F 57 49 4E 47 2E 00 D4 48 45
000057A0  DF 30 BD AC BA AD A9 BE AB B6 B0 B1 5F BD AA AB  | Observation.but|  20 CF 42 53 45 52 56 41 54 49 4F 4E A0 42 55 54
000057B0  AB B0 B1 DF B6 AC DF B8 B3 B0 A8 B6 B1 B8 D1 FF  |ton is glowing..|  54 4F 4E 20 49 53 20 47 4C 4F 57 49 4E 47 2E 00
000057C0  2B B7 BA DF AF BE B1 BA B3 DF B7 BE AC DF B9 B0  |The panel has fo|  D4 48 45 20 50 41 4E 45 4C 20 48 41 53 20 46 4F
000057D0  AA AD DF BD AA AB AB B0 B1 AC D1 DF DF 3A BE BC  |ur buttons.  Eac|  55 52 20 42 55 54 54 4F 4E 53 2E 20 20 C5 41 43
000057E0  B7 DF BD AA AB AB B0 B1 B6 AC DF B3 BE BD BA B3  |h buttonis label|  48 20 42 55 54 54 4F 4E 49 53 20 4C 41 42 45 4C
000057F0  B3 BA BB DF A8 B6 AB B7 DF AB B7 BA DF B1 BE B2  |led with the nam|  4C 45 44 20 57 49 54 48 20 54 48 45 20 4E 41 4D
00005800  BA DF B0 B9 DF AB B7 BA DF B2 BE BC B7 B6 B1 BA  |e of the machine|  45 20 4F 46 20 54 48 45 20 4D 41 43 48 49 4E 45
00005810  AB B7 BE AB DF B6 AB DF BC B0 B1 AB AD B0 B3 AC  |that it controls|  54 48 41 54 20 49 54 20 43 4F 4E 54 52 4F 4C 53
00005820  D1 DF 3E BD B0 A9 BA DF BA BE BC B7 DF BD AA AB  |. Above each but|  2E 20 C1 42 4F 56 45 20 45 41 43 48 20 42 55 54
00005830  AB B0 B1 D3 72 AB B7 BA AD BA DF B6 AC DF BE DF  |ton,.there is a |  54 4F 4E 2C 8D 54 48 45 52 45 20 49 53 20 41 20
00005840  AD BA BE BB B0 AA AB DF A8 B7 B6 BC B7 DF A6 B0  |readout which yo|  52 45 41 44 4F 55 54 20 57 48 49 43 48 20 59 4F
00005850  AA DF BC BE B1 B1 B0 AB 72 BB BA BC B6 AF B7 BA  |u cannot.deciphe|  55 20 43 41 4E 4E 4F 54 8D 44 45 43 49 50 48 45
00005860  AD D1 FF 26 B0 AA D8 B3 B3 DF B7 BE A9 BA DF AB  |r..You'll have t|  52 2E 00 D9 4F 55 27 4C 4C 20 48 41 56 45 20 54
00005870  B0 DF AD BA B2 B0 A9 BA DF B6 AB DF B9 B6 AD AC  |o remove it firs|  4F 20 52 45 4D 4F 56 45 20 49 54 20 46 49 52 53
00005880  AB DE FF 36 AB DF B6 AC DF AB B0 B0 DF B7 BA BE  |t!.It is too hea|  54 21 00 C9 54 20 49 53 20 54 4F 4F 20 48 45 41
00005890  A9 A6 DF AB B0 DF BC BE AD AD A6 DE FF 3E B9 AB  |vy to carry!.Aft|  56 59 20 54 4F 20 43 41 52 52 59 21 00 C1 46 54
000058A0  BA AD DF BA A7 AF BA B1 BB B6 B1 B8 DF BE DF B2  |er expending a m|  45 52 20 45 58 50 45 4E 44 49 4E 47 20 41 20 4D
000058B0  BE AC AC B6 A9 BA DF BE B2 B0 AA B1 AB DF B0 B9  |assive amount of|  41 53 53 49 56 45 20 41 4D 4F 55 4E 54 20 4F 46
000058C0  72 BA B1 BA AD B8 A6 DF BB AD BE B8 B8 B6 B1 B8  |.energy dragging|  8D 45 4E 45 52 47 59 20 44 52 41 47 47 49 4E 47
000058D0  DF AB B7 BA DF BD B0 A7 DF BE AC B6 BB BA D3 DF  | the box aside, |  20 54 48 45 20 42 4F 58 20 41 53 49 44 45 2C 20
000058E0  A6 B0 AA DF B9 B6 B1 BB 72 BE DF AC B2 BE B3 B3  |you find.a small|  59 4F 55 20 46 49 4E 44 8D 41 20 53 4D 41 4C 4C
000058F0  DF AF B3 BE AB B6 B1 AA B2 DF BD BE AD DF B6 B1  | platinum bar in|  20 50 4C 41 54 49 4E 55 4D 20 42 41 52 20 49 4E
00005900  AC B6 BB BA DF BE DF AC B2 BE B3 B3 72 BB BA AF  |side a small.dep|  53 49 44 45 20 41 20 53 4D 41 4C 4C 8D 44 45 50
00005910  AD BA AC AC B6 B0 B1 DF AB B7 BE AB DF A8 BE AC  |ression that was|  52 45 53 53 49 4F 4E 20 54 48 41 54 20 57 41 53
00005920  DF AA B1 BB BA AD B1 BA BE AB B7 DF AB B7 BA 72  | underneath the.|  20 55 4E 44 45 52 4E 45 41 54 48 20 54 48 45 8D
00005930  AB B0 B0 B3 BD B0 A7 D1 FF 28 B6 AB B7 DF B8 AD  |toolbox..With gr|  54 4F 4F 4C 42 4F 58 2E 00 D7 49 54 48 20 47 52
00005940  BA BE AB DF BA B9 B9 B0 AD AB D3 DF A6 B0 AA DF  |eat effort, you |  45 41 54 20 45 46 46 4F 52 54 2C 20 59 4F 55 20
00005950  B3 B6 B9 AB DF AB B7 BA DF BD B0 A7 72 AC B3 B6  |lift the box.sli|  4C 49 46 54 20 54 48 45 20 42 4F 58 8D 53 4C 49
00005960  B8 B7 AB B3 A6 DF BE B1 BB DF AC BA BA DF BE DF  |ghtly and see a |  47 48 54 4C 59 20 41 4E 44 20 53 45 45 20 41 20
00005970  BB BA AF AD BA AC AC B6 B0 B1 DF AA B1 BB BA AD  |depression under|  44 45 50 52 45 53 53 49 4F 4E 20 55 4E 44 45 52
00005980  DF B6 AB D1 72 2B B7 BA DF AB B0 B0 B3 BD B0 A7  | it..The toolbox|  20 49 54 2E 8D D4 48 45 20 54 4F 4F 4C 42 4F 58
00005990  DF B9 BE B3 B3 AC DF BD BE BC B4 DF AB B0 DF AB  | falls back to t|  20 46 41 4C 4C 53 20 42 41 43 4B 20 54 4F 20 54
000059A0  B7 BA DF B9 B3 B0 B0 AD DF A8 B6 AB B7 BE DF AB  |he floor witha t|  48 45 20 46 4C 4F 4F 52 20 57 49 54 48 41 20 54
000059B0  B7 AA BB DF B9 B0 AD DF A6 B0 AA DF BC B0 AA B3  |hud for you coul|  48 55 44 20 46 4F 52 20 59 4F 55 20 43 4F 55 4C
000059C0  BB DF B1 B0 DF B3 B0 B1 B8 BA AD DF B7 B0 B3 BB  |d no longer hold|  44 20 4E 4F 20 4C 4F 4E 47 45 52 20 48 4F 4C 44
000059D0  DF B6 AB 72 AA AF D1 FF 2B B7 BA DF AB B0 B0 B3  | it.up..The tool|  20 49 54 8D 55 50 2E 00 D4 48 45 20 54 4F 4F 4C
000059E0  BD B0 A7 DF BC B0 B1 AB BE B6 B1 AC DF BE B1 DF  |box contains an |  42 4F 58 20 43 4F 4E 54 41 49 4E 53 20 41 4E 20
000059F0  BE AC AC B0 AD AB B2 BA B1 AB DF B0 B9 72 AF BA  |assortment of.pe|  41 53 53 4F 52 54 4D 45 4E 54 20 4F 46 8D 50 45
00005A00  BC AA B3 B6 BE AD DF AB B0 B0 B3 AC D1 DF 26 B0  |culiar tools. Yo|  43 55 4C 49 41 52 20 54 4F 4F 4C 53 2E 20 D9 4F
00005A10  AA DF B7 BE A9 BA DF B1 BA A9 BA AD DF AC BA BA  |u have never see|  55 20 48 41 56 45 20 4E 45 56 45 52 20 53 45 45
00005A20  B1 72 BE B1 A6 AB B7 B6 B1 B8 DF AB B7 BE AB DF  |n.anything that |  4E 8D 41 4E 59 54 48 49 4E 47 20 54 48 41 54 20
00005A30  AD BA AC BA B2 BD B3 BA AC DF AB B7 BA AC BA DF  |resembles these |  52 45 53 45 4D 42 4C 45 53 20 54 48 45 53 45 20
00005A40  AB B0 B0 B3 AC D1 72 2B B7 BA A6 DF BE AD BA DF  |tools..They are |  54 4F 4F 4C 53 2E 8D D4 48 45 59 20 41 52 45 20
00005A50  AC B0 DF AC AB AD BE B1 B8 BA DF AB B7 BE AB DF  |so strange that |  53 4F 20 53 54 52 41 4E 47 45 20 54 48 41 54 20
00005A60  A6 B0 AA DF AF AD B0 BD BE BD B3 A6 72 A8 B0 AA  |you probably.wou|  59 4F 55 20 50 52 4F 42 41 42 4C 59 8D 57 4F 55
00005A70  B3 BB DF B1 B0 AB DF BD BA DF BE BD B3 BA DF AB  |ld not be able t|  4C 44 20 4E 4F 54 20 42 45 20 41 42 4C 45 20 54
00005A80  B0 DF AA AC BA DF AB B7 BA B2 DF B6 B9 DF A6 B0  |o use them if yo|  4F 20 55 53 45 20 54 48 45 4D 20 49 46 20 59 4F
00005A90  AA 72 BA A9 BA B1 DF B4 B1 BA A8 DF A8 B7 BA B1  |u.even knew when|  55 8D 45 56 45 4E 20 4B 4E 45 57 20 57 48 45 4E
00005AA0  DF AB B0 DF AA AC BA DF AB B7 BA B2 DE FF 26 B0  | to use them!.Yo|  20 54 4F 20 55 53 45 20 54 48 45 4D 21 00 D9 4F
00005AB0  AA DF BC BE B1 B1 B0 AB DF AB BE B4 BA DF AB B7  |u cannot take th|  55 20 43 41 4E 4E 4F 54 20 54 41 4B 45 20 54 48
00005AC0  BA B2 DF AC B6 B1 BC BA DF A6 B0 AA DF BB B0 DF  |em since you do |  45 4D 20 53 49 4E 43 45 20 59 4F 55 20 44 4F 20
00005AD0  B1 B0 AB 72 BA A9 BA B1 DF B4 B1 B0 A8 DF A8 B7  |not.even know wh|  4E 4F 54 8D 45 56 45 4E 20 4B 4E 4F 57 20 57 48
00005AE0  B6 BC B7 DF BA B1 BB DF B6 AC DF AB B7 BA DF B7  |ich end is the h|  49 43 48 20 45 4E 44 20 49 53 20 54 48 45 20 48
00005AF0  BE B1 BB B3 BA DE FF 3B B0 DF A6 B0 AA DF BA B1  |andle!.Do you en|  41 4E 44 4C 45 21 00 C4 4F 20 59 4F 55 20 45 4E
00005B00  B5 B0 A6 DF BB AD BE B8 B8 B6 B1 B8 DF B7 BA BE  |joy dragging hea|  4A 4F 59 20 44 52 41 47 47 49 4E 47 20 48 45 41
00005B10  A9 A6 DF B0 BD B5 BA BC AB AC 72 BE AD B0 AA B1  |vy objects.aroun|  56 59 20 4F 42 4A 45 43 54 53 8D 41 52 4F 55 4E
00005B20  BB C0 FF 28 B6 AB B7 DF B8 AD BA BE AB DF BA B9  |d?.With great ef|  44 3F 00 D7 49 54 48 20 47 52 45 41 54 20 45 46
00005B30  B9 B0 AD AB D3 DF A6 B0 AA DF B3 B6 B9 AB DF AB  |fort, you lift t|  46 4F 52 54 2C 20 59 4F 55 20 4C 49 46 54 20 54
00005B40  B7 BA DF BD B0 A7 DF BE B1 BB 72 AC BA BA DF BE  |he box and.see a|  48 45 20 42 4F 58 20 41 4E 44 8D 53 45 45 20 41
00005B50  BD AC B0 B3 AA AB BA B3 A6 DF B1 B0 AB B7 B6 B1  |bsolutely nothin|  42 53 4F 4C 55 54 45 4C 59 20 4E 4F 54 48 49 4E
00005B60  B8 DF B0 B9 DF B6 B1 AB BA AD BA AC AB DF AA B1  |g of interest un|  47 20 4F 46 20 49 4E 54 45 52 45 53 54 20 55 4E
00005B70  BB BA AD B6 AB D1 FF 2B B7 BA DF AF B3 BE AB B6  |derit..The plati|  44 45 52 49 54 2E 00 D4 48 45 20 50 4C 41 54 49
00005B80  B1 AA B2 DF BD BE AD DF B6 AC DF AC B2 BE B3 B3  |num bar is small|  4E 55 4D 20 42 41 52 20 49 53 20 53 4D 41 4C 4C
00005B90  DF BA B1 B0 AA B8 B7 DF AB B0 DF B9 B6 AB 72 B6  | enough to fit.i|  20 45 4E 4F 55 47 48 20 54 4F 20 46 49 54 8D 49
00005BA0  B1 DF AB B7 BA DF AF BE B3 B2 DF B0 B9 DF A6 B0  |n the palm of yo|  4E 20 54 48 45 20 50 41 4C 4D 20 4F 46 20 59 4F
00005BB0  AA AD DF B7 BE B1 BB D1 DF 2B B7 BA AD BA DF B6  |ur hand. There i|  55 52 20 48 41 4E 44 2E 20 D4 48 45 52 45 20 49
00005BC0  AC DF BE B1 72 B6 B1 AC BC AD B6 AF AB B6 B0 B1  |s an.inscription|  53 20 41 4E 8D 49 4E 53 43 52 49 50 54 49 4F 4E
00005BD0  DF B0 B1 DF B6 AB D1 FF 2B B7 BA DF B6 B1 AC BC  | on it..The insc|  20 4F 4E 20 49 54 2E 00 D4 48 45 20 49 4E 53 43
00005BE0  AD B6 AF AB B6 B0 B1 DF B6 B1 DF AB B7 BE AB DF  |ription in that |  52 49 50 54 49 4F 4E 20 49 4E 20 54 48 41 54 20
00005BF0  AC AB AD BE B1 B8 BA DF B3 BE B1 B8 AA BE B8 BA  |strange language|  53 54 52 41 4E 47 45 20 4C 41 4E 47 55 41 47 45
00005C00  AC BE A6 AC DF D8 AF AD BA BC B6 AC BA B3 A6 DF  |says 'precisely |  53 41 59 53 20 27 50 52 45 43 49 53 45 4C 59 20
00005C10  CC CF CF DF B8 AD BE B2 AC D8 D1 DF DF 3A A9 BA  |300 grams'.  Eve|  33 30 30 20 47 52 41 4D 53 27 2E 20 20 C5 56 45
00005C20  AD A6 AB B7 B6 B1 B8 72 B6 B1 DF AB B7 B6 AC DF  |rything.in this |  52 59 54 48 49 4E 47 8D 49 4E 20 54 48 49 53 20
00005C30  AF B3 BE BC BA DF B6 AC DF AE AA BA BA AD D1 FF  |place is queer..|  50 4C 41 43 45 20 49 53 20 51 55 45 45 52 2E 00
00005C40  2B B7 BA DF AB B0 B0 B3 BD B0 A7 DF B6 AC DF BE  |The toolbox is a|  D4 48 45 20 54 4F 4F 4C 42 4F 58 20 49 53 20 41
00005C50  BD B0 AA AB DF AB B7 BA DF AC B6 A5 BA DF B0 B9  |bout the size of|  42 4F 55 54 20 54 48 45 20 53 49 5A 45 20 4F 46
00005C60  DF BE 72 BD AD BA BE BB BD B0 A7 DF BE B1 BB DF  | a.breadbox and |  20 41 8D 42 52 45 41 44 42 4F 58 20 41 4E 44 20
00005C70  BE BD B0 AA AB DF BE AC DF B6 B1 AB BA AD BA AC  |about as interes|  41 42 4F 55 54 20 41 53 20 49 4E 54 45 52 45 53
00005C80  AB B6 B1 B8 D1 72 36 B1 AC B6 BB BA D3 DF AB B7  |ting..Inside, th|  54 49 4E 47 2E 8D C9 4E 53 49 44 45 2C 20 54 48
00005C90  BA AD BA DF BE AD BA DF AB B0 B0 B3 AC D1 FF 3E  |ere are tools..A|  45 52 45 20 41 52 45 20 54 4F 4F 4C 53 2E 00 C1
00005CA0  DF A8 BE AB BC B7 BA BB DF AF B0 AB DF B1 BA A9  | watched pot nev|  20 57 41 54 43 48 45 44 20 50 4F 54 20 4E 45 56
00005CB0  BA AD DF BD B0 B6 B3 AC D1 FF 2B B7 BA DF AC B2  |er boils..The sm|  45 52 20 42 4F 49 4C 53 2E 00 D4 48 45 20 53 4D
00005CC0  BE B3 B3 DF B8 B0 B3 BB DF BC AA BD BA DF B7 BE  |all gold cube ha|  41 4C 4C 20 47 4F 4C 44 20 43 55 42 45 20 48 41
00005CD0  AC DF B9 B6 A9 BA DF AF AD B0 B1 B8 AC 72 AF AD  |s five prongs.pr|  53 20 46 49 56 45 20 50 52 4F 4E 47 53 8D 50 52
00005CE0  B0 AB AD AA BB B6 B1 B8 DF B0 B1 DF B0 B1 BA DF  |otruding on one |  4F 54 52 55 44 49 4E 47 20 4F 4E 20 4F 4E 45 20
00005CF0  AC B6 BB BA D1 DF DF 2B B7 BA DF B9 B0 AA AD DF  |side.  The four |  53 49 44 45 2E 20 20 D4 48 45 20 46 4F 55 52 20
00005D00  AF AD B0 B1 B8 AC B6 B1 DF AB B7 BA DF BC B0 AD  |prongsin the cor|  50 52 4F 4E 47 53 49 4E 20 54 48 45 20 43 4F 52
00005D10  B1 BA AD AC DF BE AD BA DF AB A8 B0 DF BC BA B1  |ners are two cen|  4E 45 52 53 20 41 52 45 20 54 57 4F 20 43 45 4E
00005D20  AB B6 B2 BA AB BA AD AC DF B3 B0 B1 B8 72 BE B1  |timeters long.an|  54 49 4D 45 54 45 52 53 20 4C 4F 4E 47 8D 41 4E
00005D30  BB DF AB B7 BA DF BC BA B1 AB BA AD DF AF AD B0  |d the center pro|  44 20 54 48 45 20 43 45 4E 54 45 52 20 50 52 4F
00005D40  B1 B8 DF B6 AC DF B0 B1 BA DF BC BA B1 AB B6 B2  |ng is one centim|  4E 47 20 49 53 20 4F 4E 45 20 43 45 4E 54 49 4D
00005D50  BA AB BA AD 72 B3 B0 B1 B8 D1 DF 30 B1 DF AB B7  |eter.long. On th|  45 54 45 52 8D 4C 4F 4E 47 2E 20 CF 4E 20 54 48
00005D60  BA DF B0 AB B7 BA AD DF AC B6 BB BA D3 DF AB B7  |e other side, th|  45 20 4F 54 48 45 52 20 53 49 44 45 2C 20 54 48
00005D70  BA AD BA DF B6 AC DF AB B7 BA 72 B0 B2 B1 B6 AF  |ere is the.omnip|  45 52 45 20 49 53 20 54 48 45 8D 4F 4D 4E 49 50
00005D80  AD BA AC BA B1 AB DF 3E A5 AB BA BC DF BC BE B3  |resent Aztec cal|  52 45 53 45 4E 54 20 C1 5A 54 45 43 20 43 41 4C
00005D90  BA B1 BB BE AD D1 FF 26 B0 AA DF B7 B0 B3 BB DF  |endar..You hold |  45 4E 44 41 52 2E 00 D9 4F 55 20 48 4F 4C 44 20
00005DA0  AB B7 BA DF BC AA BD BA DF B6 B1 DF A6 B0 AA AD  |the cube in your|  54 48 45 20 43 55 42 45 20 49 4E 20 59 4F 55 52
00005DB0  DF B7 BE B1 BB DF BE BB B2 B6 AD B6 B1 B8 72 B6  | hand admiring.i|  20 48 41 4E 44 20 41 44 4D 49 52 49 4E 47 8D 49
00005DC0  AB AC DF BD BA BE AA AB A6 DF BE B1 BB DF A8 B0  |ts beauty and wo|  54 53 20 42 45 41 55 54 59 20 41 4E 44 20 57 4F
00005DD0  B1 BB BA AD DF B6 B9 DF A6 B0 AA DF A8 B6 B3 B3  |nder if you will|  4E 44 45 52 20 49 46 20 59 4F 55 20 57 49 4C 4C
00005DE0  DF BD BA 72 BE BD B3 BA DF AB B0 DF BB B6 AC AF  | be.able to disp|  20 42 45 8D 41 42 4C 45 20 54 4F 20 44 49 53 50
00005DF0  B3 BE A6 DF A6 B0 AA AD DF B9 B6 B1 BB AC D1 DF  |lay your finds. |  4C 41 59 20 59 4F 55 52 20 46 49 4E 44 53 2E 20
00005E00  36 B1 DF A6 B0 AA AD 72 BA A7 BC B6 AB BA B2 BA  |In your.exciteme|  C9 4E 20 59 4F 55 52 8D 45 58 43 49 54 45 4D 45
00005E10  B1 AB D3 DF A6 B0 AA DF BE B3 B2 B0 AC AB DF B0  |nt, you almost o|  4E 54 2C 20 59 4F 55 20 41 4C 4D 4F 53 54 20 4F
00005E20  A9 BA AD B3 B0 B0 B4 DF AB B7 BA 72 B2 B0 A9 BA  |verlook the.move|  56 45 52 4C 4F 4F 4B 20 54 48 45 8D 4D 4F 56 45
00005E30  B2 BA B1 AB DF B0 BC BC AA AD AD B6 B1 B8 DF B6  |ment occurring i|  4D 45 4E 54 20 4F 43 43 55 52 52 49 4E 47 20 49
00005E40  B1 DF AB B7 BA DF AD B0 B0 B2 D1 DF 2B B7 BA 72  |n the room. The.|  4E 20 54 48 45 20 52 4F 4F 4D 2E 20 D4 48 45 8D
00005E50  BC B0 B3 AA B2 B1 DF B6 AC DF BB B6 AC BE AF AF  |column is disapp|  43 4F 4C 55 4D 4E 20 49 53 20 44 49 53 41 50 50
00005E60  BA BE AD B6 B1 B8 DF B6 B1 AB B0 DF AB B7 BA DF  |earing into the |  45 41 52 49 4E 47 20 49 4E 54 4F 20 54 48 45 20
00005E70  B9 B3 B0 B0 AD DE 72 72 3E AC DF B6 AB DF BD BA  |floor!..As it be|  46 4C 4F 4F 52 21 8D 8D C1 53 20 49 54 20 42 45
00005E80  BC B0 B2 BA AC DF B9 B3 AA AC B7 DF A8 B6 AB B7  |comes flush with|  43 4F 4D 45 53 20 46 4C 55 53 48 20 57 49 54 48
00005E90  DF AB B7 BA DF B9 B3 B0 B0 AD D3 DF AB B7 BA 72  | the floor, the.|  20 54 48 45 20 46 4C 4F 4F 52 2C 20 54 48 45 8D
00005EA0  A8 BE B3 B3 AC DF BE B1 BB DF BC BA B6 B3 B6 B1  |walls and ceilin|  57 41 4C 4C 53 20 41 4E 44 20 43 45 49 4C 49 4E
00005EB0  B8 AC DF BC B0 B2 BA DF BC AD BE AC B7 B6 B1 B8  |gs come crashing|  47 53 20 43 4F 4D 45 20 43 52 41 53 48 49 4E 47
00005EC0  DF BB B0 A8 B1 DF B0 B1 AB B0 AF DF B0 B9 DF A6  | down ontop of y|  20 44 4F 57 4E 20 4F 4E 54 4F 50 20 4F 46 20 59
00005ED0  B0 AA D1 DF 26 B0 AA DF BE AD BA DF BC AD AA AC  |ou. You are crus|  4F 55 2E 20 D9 4F 55 20 41 52 45 20 43 52 55 53
00005EE0  B7 BA BB DF BD A6 DF AB B7 BA B6 AD 72 A8 BA B6  |hed by their.wei|  48 45 44 20 42 59 20 54 48 45 49 52 8D 57 45 49
00005EF0  B8 B7 AB D1 DF 26 B0 AA DF BB B6 BA DE FF B9 B0  |ght. You die!.fo|  47 48 54 2E 20 D9 4F 55 20 44 49 45 21 00 46 4F
00005F00  AD D0 A8 B6 AB B7 DF A8 B7 BE AB C0 FF 2B B7 BA  |r/with what?.The|  52 2F 57 49 54 48 20 57 48 41 54 3F 00 D4 48 45
00005F10  DF AF B3 BE AB B6 B1 AA B2 DF BD BE AD DF B6 AC  | platinum bar is|  20 50 4C 41 54 49 4E 55 4D 20 42 41 52 20 49 53
00005F20  DF B1 B0 A8 DF B3 A6 B6 B1 B8 DF B0 B1 DF AB B7  | now lying on th|  20 4E 4F 57 20 4C 59 49 4E 47 20 4F 4E 20 54 48
00005F30  BA 72 BC B0 B3 AA B2 B1 DF BE B1 BB DF AB B7 BA  |e.column and the|  45 8D 43 4F 4C 55 4D 4E 20 41 4E 44 20 54 48 45
00005F40  DF BC AA BD BA DF B6 AC DF B6 B1 DF AB B7 BA DF  | cube is in the |  20 43 55 42 45 20 49 53 20 49 4E 20 54 48 45 20
00005F50  AF BE B3 B2 DF B0 B9 72 A6 B0 AA AD DF B7 BE B1  |palm of.your han|  50 41 4C 4D 20 4F 46 8D 59 4F 55 52 20 48 41 4E
00005F60  BB D1 FF 3E AC DF A6 B0 AA DF B3 BE A6 DF B6 AB  |d..As you lay it|  44 2E 00 C1 53 20 59 4F 55 20 4C 41 59 20 49 54
00005F70  DF B0 B1 DF AB B7 BA DF BC B0 B3 AA B2 B1 D3 DF  | on the column, |  20 4F 4E 20 54 48 45 20 43 4F 4C 55 4D 4E 2C 20
00005F80  AB B7 BA 72 A8 BE B3 B3 AC DF BE B1 BB DF BC BA  |the.walls and ce|  54 48 45 8D 57 41 4C 4C 53 20 41 4E 44 20 43 45
00005F90  B6 B3 B6 B1 B8 DF BC B0 B3 B3 BE AF AC BA DF BE  |iling collapse a|  49 4C 49 4E 47 20 43 4F 4C 4C 41 50 53 45 20 41
00005FA0  B1 BB DF A6 B0 AA DF BB B6 BA 72 B9 AD B0 B2 DF  |nd you die.from |  4E 44 20 59 4F 55 20 44 49 45 8D 46 52 4F 4D 20
00005FB0  AB B7 BA DF A8 BA B6 B8 B7 AB DF B0 B9 DF AB B7  |the weight of th|  54 48 45 20 57 45 49 47 48 54 20 4F 46 20 54 48
00005FC0  BA DF AD B0 BC B4 AC D1 FF 3E AC DF A6 B0 AA DF  |e rocks..As you |  45 20 52 4F 43 4B 53 2E 00 C1 53 20 59 4F 55 20
00005FD0  AC A8 BE AF DF AB B7 BA DF AC AF BA BE AD DF AB  |swap the spear t|  53 57 41 50 20 54 48 45 20 53 50 45 41 52 20 54
00005FE0  B6 AF DF B9 B0 AD DF AB B7 BA DF BC AA BD BA D3  |ip for the cube,|  49 50 20 46 4F 52 20 54 48 45 20 43 55 42 45 2C
00005FF0  72 AB B7 BA DF A8 BE B3 B3 AC DF BE B1 BB DF BC  |.the walls and c|  8D 54 48 45 20 57 41 4C 4C 53 20 41 4E 44 20 43
00006000  BA B6 B3 B6 B1 B8 AC DF BC AD AA B2 BD B3 BA DF  |eilings crumble |  45 49 4C 49 4E 47 53 20 43 52 55 4D 42 4C 45 20
00006010  BE B1 BB DF B4 B6 B3 B3 72 A6 B0 AA D1 FF 3A B1  |and kill.you..En|  41 4E 44 20 4B 49 4C 4C 8D 59 4F 55 2E 00 C5 4E
00006020  BC AD A6 AF AB BA BB DF BB BE AB BE DF B9 B6 B3  |crypted data fil|  43 52 59 50 54 45 44 20 44 41 54 41 20 46 49 4C
00006030  B3 AC DF AB B7 BA DF AC BC AD BA BA B1 D8 AC 72  |ls the screen's.|  4C 53 20 54 48 45 20 53 43 52 45 45 4E 27 53 8D
00006040  BC BA B1 AB BA AD D1 FF 2B B7 BA DF AC BC AD BA  |center..The scre|  43 45 4E 54 45 52 2E 00 D4 48 45 20 53 43 52 45
00006050  BA B1 DF AB AA AD B1 BA BB DF B6 AB AC BA B3 B9  |en turned itself|  45 4E 20 54 55 52 4E 45 44 20 49 54 53 45 4C 46
00006060  DF B0 B1 DF BE AC DF A6 B0 AA 72 BA B1 AB BA AD  | on as you.enter|  20 4F 4E 20 41 53 20 59 4F 55 8D 45 4E 54 45 52
00006070  BA BB DF AB B7 BA DF AD B0 B0 B2 DE DF 3E B1 DF  |ed the room! An |  45 44 20 54 48 45 20 52 4F 4F 4D 21 20 C1 4E 20
00006080  B6 B2 BE B8 BA DF BC AD A6 AC AB BE B3 B3 B6 A5  |image crystalliz|  49 4D 41 47 45 20 43 52 59 53 54 41 4C 4C 49 5A
00006090  BA AC D1 72 FF 2B B7 BA DF AC BC AD BA BA B1 DF  |es...The screen |  45 53 2E 8D 00 D4 48 45 20 53 43 52 45 45 4E 20
000060A0  BC B0 B1 AB BE B6 B1 AC DF BE DF AC B2 BE B3 B3  |contains a small|  43 4F 4E 54 41 49 4E 53 20 41 20 53 4D 41 4C 4C
000060B0  DF AC B0 B3 BE AD 72 AC A6 AC AB BA B2 DF A8 B6  | solar.system wi|  20 53 4F 4C 41 52 8D 53 59 53 54 45 4D 20 57 49
000060C0  AB B7 DF AB A8 B0 DF AF B3 BE B1 BA AB AC DF B6  |th two planets i|  54 48 20 54 57 4F 20 50 4C 41 4E 45 54 53 20 49
000060D0  B1 DF AB B7 BA DF BD B0 AB AB B0 B2 72 B3 BA B9  |n the bottom.lef|  4E 20 54 48 45 20 42 4F 54 54 4F 4D 8D 4C 45 46
000060E0  AB DF B7 BE B1 BB DF BC B0 AD B1 BA AD DF BE B1  |t hand corner an|  54 20 48 41 4E 44 20 43 4F 52 4E 45 52 20 41 4E
000060F0  BB DF BE DF AC B2 BE B3 B3 DF AC AB BE AD 72 AC  |d a small star.s|  44 20 41 20 53 4D 41 4C 4C 20 53 54 41 52 8D 53
00006100  A6 AC AB BA B2 DF B6 B1 DF AB B7 BA DF AA AF AF  |ystem in the upp|  59 53 54 45 4D 20 49 4E 20 54 48 45 20 55 50 50
00006110  BA AD DF AD B6 B8 B7 AB D3 DF B9 B0 B3 B3 B0 A8  |er right, follow|  45 52 20 52 49 47 48 54 2C 20 46 4F 4C 4C 4F 57
00006120  BA BB DF BD A6 72 AB B7 BA DF B1 AA B2 BD BA AD  |ed by.the number|  45 44 20 42 59 8D 54 48 45 20 4E 55 4D 42 45 52
00006130  DF CB D1 CC D1 DF 2B B7 BA DF B8 AD BA BA B4 DF  | 4.3. The greek |  20 34 2E 33 2E 20 D4 48 45 20 47 52 45 45 4B 20
00006140  AC A6 B2 BD B0 B3 DF BE B3 AF B7 BE 72 B6 AC DF  |symbol alpha.is |  53 59 4D 42 4F 4C 20 41 4C 50 48 41 8D 49 53 20
00006150  AB B0 DF B6 AB AC DF B3 BA B9 AB D1 FF 2B B7 BA  |to its left..The|  54 4F 20 49 54 53 20 4C 45 46 54 2E 00 D4 48 45
00006160  DF AC BC AD BA BA B1 DF BC B0 B1 AB BE B6 B1 AC  | screen contains|  20 53 43 52 45 45 4E 20 43 4F 4E 54 41 49 4E 53
00006170  DF BE DF B3 BE AD B8 BA DF AC B0 B3 BE AD DF AC  | a large solar s|  20 41 20 4C 41 52 47 45 20 53 4F 4C 41 52 20 53
00006180  A6 AC AB BA B2 A8 B6 AB B7 DF AB A8 BA B1 AB A6  |ystemwith twenty|  59 53 54 45 4D 57 49 54 48 20 54 57 45 4E 54 59
00006190  D2 B9 B6 A9 BA DF AF B3 BE B1 BA AB AC DF B6 B1  |-five planets in|  2D 46 49 56 45 20 50 4C 41 4E 45 54 53 20 49 4E
000061A0  DF AB B7 BA DF BD B0 AB AB B0 B2 72 B3 BA B9 AB  | the bottom.left|  20 54 48 45 20 42 4F 54 54 4F 4D 8D 4C 45 46 54
000061B0  DF B7 BE B1 BB DF BC B0 AD B1 BA AD DF BE B1 BB  | hand corner and|  20 48 41 4E 44 20 43 4F 52 4E 45 52 20 41 4E 44
000061C0  DF BE DF BD B6 B1 BE AD A6 DF AC AB BE AD 72 AC  | a binary star.s|  20 41 20 42 49 4E 41 52 59 20 53 54 41 52 8D 53
000061D0  A6 AC AB BA B2 DF B6 B1 DF AB B7 BA DF AA AF AF  |ystem in the upp|  59 53 54 45 4D 20 49 4E 20 54 48 45 20 55 50 50
000061E0  BA AD DF AD B6 B8 B7 AB D3 DF B9 B0 B3 B3 B0 A8  |er right, follow|  45 52 20 52 49 47 48 54 2C 20 46 4F 4C 4C 4F 57
000061F0  BA BB DF BD A6 72 AB B7 BA DF B1 AA B2 BD BA AD  |ed by.the number|  45 44 20 42 59 8D 54 48 45 20 4E 55 4D 42 45 52
00006200  DF CD CF D1 C8 D1 DF 2B B7 BA DF B8 AD BA BA B4  | 20.7. The greek|  20 32 30 2E 37 2E 20 D4 48 45 20 47 52 45 45 4B
00006210  DF AC A6 B2 BD B0 B3 72 B8 BE B2 B2 BE DF B6 AC  | symbol.gamma is|  20 53 59 4D 42 4F 4C 8D 47 41 4D 4D 41 20 49 53
00006220  DF AB B0 DF B6 AB AC DF B3 BA B9 AB D1 FF 2B B7  | to its left..Th|  20 54 4F 20 49 54 53 20 4C 45 46 54 2E 00 D4 48
00006230  BA DF AC BC AD BA BA B1 DF BC B0 B1 AB BE B6 B1  |e screen contain|  45 20 53 43 52 45 45 4E 20 43 4F 4E 54 41 49 4E
00006240  AC DF BE DF AC B0 B3 BE AD DF AC A6 AC AB BA B2  |s a solar system|  53 20 41 20 53 4F 4C 41 52 20 53 59 53 54 45 4D
00006250  DF A8 B6 AB B7 72 B1 B6 B1 BA DF AF B3 BE B1 BA  | with.nine plane|  20 57 49 54 48 8D 4E 49 4E 45 20 50 4C 41 4E 45
00006260  AB AC DF B6 B1 DF AB B7 BA DF BD B0 AB AB B0 B2  |ts in the bottom|  54 53 20 49 4E 20 54 48 45 20 42 4F 54 54 4F 4D
00006270  DF B3 BA B9 AB DF B7 BE B1 BB 72 BC B0 AD B1 BA  | left hand.corne|  20 4C 45 46 54 20 48 41 4E 44 8D 43 4F 52 4E 45
00006280  AD DF BE B1 BB DF BE DF AC B6 B1 B8 B3 BA DF AC  |r and a single s|  52 20 41 4E 44 20 41 20 53 49 4E 47 4C 45 20 53
00006290  AB BE AD DF AC A6 AC AB BA B2 DF B6 B1 DF AB B7  |tar system in th|  54 41 52 20 53 59 53 54 45 4D 20 49 4E 20 54 48
000062A0  BA 72 AA AF AF BA AD DF AD B6 B8 B7 AB D3 DF B9  |e.upper right, f|  45 8D 55 50 50 45 52 20 52 49 47 48 54 2C 20 46
000062B0  B0 B3 B3 B0 A8 BA BB DF BD A6 DF AB B7 BA DF B1  |ollowed by the n|  4F 4C 4C 4F 57 45 44 20 42 59 20 54 48 45 20 4E
000062C0  AA B2 BD BA AD DF CF D1 CF D1 2B B7 BA DF B8 AD  |umber 0.0.The gr|  55 4D 42 45 52 20 30 2E 30 2E D4 48 45 20 47 52
000062D0  BA BA B4 DF AC A6 B2 BD B0 B3 DF AF B7 B6 DF B6  |eek symbol phi i|  45 45 4B 20 53 59 4D 42 4F 4C 20 50 48 49 20 49
000062E0  AC DF AB B0 DF B6 AB AC DF B3 BA B9 AB D1 FF 2B  |s to its left..T|  53 20 54 4F 20 49 54 53 20 4C 45 46 54 2E 00 D4
000062F0  B7 BA DF AC BC AD BA BA B1 DF BC B0 B1 AB BE B6  |he screen contai|  48 45 20 53 43 52 45 45 4E 20 43 4F 4E 54 41 49
00006300  B1 AC DF BE DF AC B2 BE B3 B3 DF AC B0 B3 BE AD  |ns a small solar|  4E 53 20 41 20 53 4D 41 4C 4C 20 53 4F 4C 41 52
00006310  DF AC A6 AC AB BA B2 A8 B6 AB B7 DF AB A8 BA B3  | systemwith twel|  20 53 59 53 54 45 4D 57 49 54 48 20 54 57 45 4C
00006320  A9 BA DF AF B3 BE B1 BA AB AC DF B6 B1 DF AB B7  |ve planets in th|  56 45 20 50 4C 41 4E 45 54 53 20 49 4E 20 54 48
00006330  BA DF BD B0 AB AB B0 B2 DF B3 BA B9 AB 72 B7 BE  |e bottom left.ha|  45 20 42 4F 54 54 4F 4D 20 4C 45 46 54 8D 48 41
00006340  B1 BB DF BC B0 AD B1 BA AD DF BE B1 BB DF BE DF  |nd corner and a |  4E 44 20 43 4F 52 4E 45 52 20 41 4E 44 20 41 20
00006350  AB AD B6 BE AD A6 DF AC AB BE AD DF AC A6 AC AB  |triary star syst|  54 52 49 41 52 59 20 53 54 41 52 20 53 59 53 54
00006360  BA B2 DF B6 B1 72 AB B7 BA DF AA AF AF BA AD DF  |em in.the upper |  45 4D 20 49 4E 8D 54 48 45 20 55 50 50 45 52 20
00006370  AD B6 B8 B7 AB D3 DF B9 B0 B3 B3 B0 A8 BA BB DF  |right, followed |  52 49 47 48 54 2C 20 46 4F 4C 4C 4F 57 45 44 20
00006380  BD A6 DF AB B7 BA DF B1 AA B2 BD BA AD 72 CE CD  |by the number.12|  42 59 20 54 48 45 20 4E 55 4D 42 45 52 8D 31 32
00006390  CF D1 C6 D1 DF 2B B7 BA DF B8 AD BA BA B4 DF AC  |0.9. The greek s|  30 2E 39 2E 20 D4 48 45 20 47 52 45 45 4B 20 53
000063A0  A6 B2 BD B0 B3 DF AB B7 BA AB BE DF B6 AC DF AB  |ymbol theta is t|  59 4D 42 4F 4C 20 54 48 45 54 41 20 49 53 20 54
000063B0  B0 DF B6 AB AC 72 B3 BA B9 AB D1 FF 2B B7 BA DF  |o its.left..The |  4F 20 49 54 53 8D 4C 45 46 54 2E 00 D4 48 45 20
000063C0  AC BC AD BA BA B1 DF B6 AC DF BD B3 BE B1 B4 D1  |screen is blank.|  53 43 52 45 45 4E 20 49 53 20 42 4C 41 4E 4B 2E
000063D0  FF 2B B7 BA DF BB B6 BE B3 DF B6 AC DF AC BA AB  |.The dial is set|  00 D4 48 45 20 44 49 41 4C 20 49 53 20 53 45 54
000063E0  DF AB B0 DF CE D1 FF 2B B7 BA DF BB B6 BE B3 DF  | to 1..The dial |  20 54 4F 20 31 2E 00 D4 48 45 20 44 49 41 4C 20
000063F0  B6 AC DF AC BA AB DF AB B0 DF CD D1 FF 2B B7 BA  |is set to 2..The|  49 53 20 53 45 54 20 54 4F 20 32 2E 00 D4 48 45
00006400  DF BB B6 BE B3 DF B6 AC DF AC BA AB DF AB B0 DF  | dial is set to |  20 44 49 41 4C 20 49 53 20 53 45 54 20 54 4F 20
00006410  CC D1 FF 2B B7 BA DF BB B6 BE B3 DF B6 AC DF AC  |3..The dial is s|  33 2E 00 D4 48 45 20 44 49 41 4C 20 49 53 20 53
00006420  BA AB DF AB B0 DF CB D1 FF 2B B7 BA DF BE B3 B6  |et to 4..The ali|  45 54 20 54 4F 20 34 2E 00 D4 48 45 20 41 4C 49
00006430  BA B1 DF B6 AC DF A9 BA AD A6 DF B0 B3 BB DF D7  |en is very old (|  45 4E 20 49 53 20 56 45 52 59 20 4F 4C 44 20 28
00006440  B0 AD DF B3 B0 B0 B4 AC DF B6 AB 72 BE B1 A6 A8  |or looks it.anyw|  4F 52 20 4C 4F 4F 4B 53 20 49 54 8D 41 4E 59 57
00006450  BE A6 D6 DF BE B1 BB DF B6 AC DF BE BD B0 AA AB  |ay) and is about|  41 59 29 20 41 4E 44 20 49 53 20 41 42 4F 55 54
00006460  DF A6 B0 AA AD DF AC B6 A5 BA D1 FF 2B B7 BA DF  | your size..The |  20 59 4F 55 52 20 53 49 5A 45 2E 00 D4 48 45 20
00006470  BE B3 B6 BA B1 DF BB B0 BA AC DF B1 B0 AB DF AC  |alien does not s|  41 4C 49 45 4E 20 44 4F 45 53 20 4E 4F 54 20 53
00006480  BA BA B2 DF AB B0 DF BD BA DF A9 BA AD A6 72 AC  |eem to be very.s|  45 45 4D 20 54 4F 20 42 45 20 56 45 52 59 8D 53
00006490  AB BA BE BB A6 DF B0 B1 DF B6 AB AC DF B9 BA BA  |teady on its fee|  54 45 41 44 59 20 4F 4E 20 49 54 53 20 46 45 45
000064A0  AB DF BE B1 BB DF AC BA BA B2 AC DF AB B0 DF BD  |t and seems to b|  54 20 41 4E 44 20 53 45 45 4D 53 20 54 4F 20 42
000064B0  BA DF A9 BA AD A6 72 A8 BA BE B4 D1 FF 2B B7 BA  |e very.weak..The|  45 20 56 45 52 59 8D 57 45 41 4B 2E 00 D4 48 45
000064C0  DF BE B3 B6 BA B1 DF B6 AC DF A9 BA AD A6 DF B3  | alien is very l|  20 41 4C 49 45 4E 20 49 53 20 56 45 52 59 20 4C
000064D0  B6 B8 B7 AB DF BE B1 BB DF A6 B0 AA DF BC BE B1  |ight and you can|  49 47 48 54 20 41 4E 44 20 59 4F 55 20 43 41 4E
000064E0  72 BC BE AD AD A6 DF B6 AB DF BA BE AC B6 B3 A6  |.carry it easily|  8D 43 41 52 52 59 20 49 54 20 45 41 53 49 4C 59
000064F0  D1 FF 2B B7 BA DF BE B3 B6 BA B1 DF A8 BE B4 BA  |..The alien wake|  2E 00 D4 48 45 20 41 4C 49 45 4E 20 57 41 4B 45
00006500  AC DF AA AF DF BE AC DF A6 B0 AA DF AB B0 AA BC  |s up as you touc|  53 20 55 50 20 41 53 20 59 4F 55 20 54 4F 55 43
00006510  B7 DF B6 AB DF BE B1 BB 72 BA A6 BA AC DF A6 B0  |h it and.eyes yo|  48 20 49 54 20 41 4E 44 8D 45 59 45 53 20 59 4F
00006520  AA DF BC AA AD B6 B0 AA AC B3 A6 D1 DF 36 AB DF  |u curiously. It |  55 20 43 55 52 49 4F 55 53 4C 59 2E 20 C9 54 20
00006530  AB AD B6 BA AC DF AB B0 DF AC AF BA BE B4 72 BD  |tries to speak.b|  54 52 49 45 53 20 54 4F 20 53 50 45 41 4B 8D 42
00006540  AA AB DF B6 AB DF B6 AC DF AB B0 B0 DF A8 BA BE  |ut it is too wea|  55 54 20 49 54 20 49 53 20 54 4F 4F 20 57 45 41
00006550  B4 D1 FF 2B B7 BA DF BE B3 B6 BA B1 DF BB AD BE  |k..The alien dra|  4B 2E 00 D4 48 45 20 41 4C 49 45 4E 20 44 52 41
00006560  A8 AC DF BD BE BC B4 DF BE AC DF A6 B0 AA DF BE  |ws back as you a|  57 53 20 42 41 43 4B 20 41 53 20 59 4F 55 20 41
00006570  AB AB BA B2 AF AB DF AB B0 72 AB B0 AA BC B7 DF  |ttempt to.touch |  54 54 45 4D 50 54 20 54 4F 8D 54 4F 55 43 48 20
00006580  B6 AB D1 DF 30 BD A9 B6 B0 AA AC B3 A6 D3 DF B6  |it. Obviously, i|  49 54 2E 20 CF 42 56 49 4F 55 53 4C 59 2C 20 49
00006590  AB DF B9 BA BA B3 AC DF AD BE AB B7 BA AD 72 B7  |t feels rather.h|  54 20 46 45 45 4C 53 20 52 41 54 48 45 52 8D 48
000065A0  BA B3 AF B3 BA AC AC D1 FF 3E AC DF A6 B0 AA DF  |elpless..As you |  45 4C 50 4C 45 53 53 2E 00 C1 53 20 59 4F 55 20
000065B0  B4 B6 B3 B3 DF AB B7 BA DF BE B3 B6 BA B1 D3 DF  |kill the alien, |  4B 49 4C 4C 20 54 48 45 20 41 4C 49 45 4E 2C 20
000065C0  BE B1 DF BE A8 B9 AA B3 DF B0 BB B0 AA AD 72 BA  |an awful odour.e|  41 4E 20 41 57 46 55 4C 20 4F 44 4F 55 52 8D 45
000065D0  B2 B6 B1 BE AB BA AC DF B9 AD B0 B2 DF B6 AB D1  |minates from it.|  4D 49 4E 41 54 45 53 20 46 52 4F 4D 20 49 54 2E
000065E0  DF 2B B7 BA DF B0 BB B0 AA AD DF AD BA AC BA B2  | The odour resem|  20 D4 48 45 20 4F 44 4F 55 52 20 52 45 53 45 4D
000065F0  BD B3 BA AC 72 AB B7 BA DF AC B2 BA B3 B3 DF B0  |bles.the smell o|  42 4C 45 53 8D 54 48 45 20 53 4D 45 4C 4C 20 4F
00006600  B9 DF AD B0 AB AB BA B1 DF BA B8 B8 AC D1 DF DF  |f rotten eggs.  |  46 20 52 4F 54 54 45 4E 20 45 47 47 53 2E 20 20
00006610  26 B0 AA DF B4 B1 B0 A8 DF AB B7 BE AB A6 B0 AA  |You know thatyou|  D9 4F 55 20 4B 4E 4F 57 20 54 48 41 54 59 4F 55
00006620  DF BE AD BA DF B6 B1 DF AB AD B0 AA BD B3 BA DF  | are in trouble |  20 41 52 45 20 49 4E 20 54 52 4F 55 42 4C 45 20
00006630  B9 B0 AD DF A6 B0 AA AD DF B4 B1 BA BA AC DF BE  |for your knees a|  46 4F 52 20 59 4F 55 52 20 4B 4E 45 45 53 20 41
00006640  AD BA 72 BD BA BC B0 B2 B6 B1 B8 DF A8 BA BE B4  |re.becoming weak|  52 45 8D 42 45 43 4F 4D 49 4E 47 20 57 45 41 4B
00006650  DF BE B1 BB DF A6 B0 AA AD DF B7 BA BE BB DF B6  | and your head i|  20 41 4E 44 20 59 4F 55 52 20 48 45 41 44 20 49
00006660  AC DF AC AF B6 B1 B1 B6 B1 B8 D1 D7 28 B7 A6 DF  |s spinning.(Why |  53 20 53 50 49 4E 4E 49 4E 47 2E 28 D7 48 59 20
00006670  B6 AC DF B6 AB DF AB B7 BE AB DF BA BE AD AB B7  |is it that earth|  49 53 20 49 54 20 54 48 41 54 20 45 41 52 54 48
00006680  B3 B6 B1 B8 AC DF B2 AA AC AB DF BB BA AC AB AD  |lings must destr|  4C 49 4E 47 53 20 4D 55 53 54 20 44 45 53 54 52
00006690  B0 A6 72 BE B1 A6 AB B7 B6 B1 B8 DF AB B7 BE AB  |oy.anything that|  4F 59 8D 41 4E 59 54 48 49 4E 47 20 54 48 41 54
000066A0  DF AB B7 BA A6 DF BB B0 DF B1 B0 AB DF AA B1 BB  | they do not und|  20 54 48 45 59 20 44 4F 20 4E 4F 54 20 55 4E 44
000066B0  BA AD AC AB BE B1 BB DE D6 72 3E AC DF AB B7 BA  |erstand!).As the|  45 52 53 54 41 4E 44 21 29 8D C1 53 20 54 48 45
000066C0  DF B8 BE AC DF B0 A9 BA AD AF B0 A8 BA AD AC DF  | gas overpowers |  20 47 41 53 20 4F 56 45 52 50 4F 57 45 52 53 20
000066D0  A6 B0 AA D3 DF A6 B0 AA DF BB B6 BA D1 FF 2B B7  |you, you die..Th|  59 4F 55 2C 20 59 4F 55 20 44 49 45 2E 00 D4 48
000066E0  BA DF BE B3 B6 BA B1 DF B6 AC DF B3 A6 B6 B1 B8  |e alien is lying|  45 20 41 4C 49 45 4E 20 49 53 20 4C 59 49 4E 47
000066F0  DF B0 B1 DF AB B7 BA DF BC B0 AB D1 FF 2B B7 BA  | on the cot..The|  20 4F 4E 20 54 48 45 20 43 4F 54 2E 00 D4 48 45
00006700  DF BE B3 B6 BA B1 DF B6 AC DF B3 A6 B6 B1 B8 DF  | alien is lying |  20 41 4C 49 45 4E 20 49 53 20 4C 59 49 4E 47 20
00006710  B0 B1 DF AB B7 BA DF AB BE BD B3 BA D1 FF 2B B7  |on the table..Th|  4F 4E 20 54 48 45 20 54 41 42 4C 45 2E 00 D4 48
00006720  BA DF AC BC AD BA BA B1 DF AC B7 B0 A8 AC DF BE  |e screen shows a|  45 20 53 43 52 45 45 4E 20 53 48 4F 57 53 20 41
00006730  DF AD BE AF B6 BB B3 A6 DF B9 B3 BE AC B7 B6 B1  | rapidly flashin|  20 52 41 50 49 44 4C 59 20 46 4C 41 53 48 49 4E
00006740  B8 DF AD BA BB 72 B3 B6 B8 B7 AB DF B6 B1 DF AB  |g red.light in t|  47 20 52 45 44 8D 4C 49 47 48 54 20 49 4E 20 54
00006750  B7 BA DF BC BA B1 AB BA AD DF A8 B6 AB B7 DF A9  |he center with v|  48 45 20 43 45 4E 54 45 52 20 57 49 54 48 20 56
00006760  BE AD B6 B0 AA AC 72 AF B0 B6 B1 AB BA AD AC DF  |arious.pointers |  41 52 49 4F 55 53 8D 50 4F 49 4E 54 45 52 53 20
00006770  AD BA B8 B6 AC AB BA AD B6 B1 B8 DF AD BE AB B7  |registering rath|  52 45 47 49 53 54 45 52 49 4E 47 20 52 41 54 48
00006780  BA AD DF B3 B0 A8 72 AD BA BE BB B6 B1 B8 AC D1  |er low.readings.|  45 52 20 4C 4F 57 8D 52 45 41 44 49 4E 47 53 2E
00006790  FF 2B B7 BA DF AC BC AD BA BA B1 DF AC B7 B0 A8  |.The screen show|  00 D4 48 45 20 53 43 52 45 45 4E 20 53 48 4F 57
000067A0  AC DF BE DF AC B3 B0 A8 B3 A6 DF B9 B3 BE AC B7  |s a slowly flash|  53 20 41 20 53 4C 4F 57 4C 59 20 46 4C 41 53 48
000067B0  B6 B1 B8 72 A6 BA B3 B3 B0 A8 DF B3 B6 B8 B7 AB  |ing.yellow light|  49 4E 47 8D 59 45 4C 4C 4F 57 20 4C 49 47 48 54
000067C0  DF BE B1 BB DF AB B7 BA DF AF B0 B6 B1 AB BA AD  | and the pointer|  20 41 4E 44 20 54 48 45 20 50 4F 49 4E 54 45 52
000067D0  AC DF B7 BE A9 BA 72 AC AB BE BD B3 B6 A5 BA BB  |s have.stablized|  53 20 48 41 56 45 8D 53 54 41 42 4C 49 5A 45 44
000067E0  D1 FF 2B B7 BA DF BE B3 B6 BA B1 DF B6 AC DF AC  |..The alien is s|  2E 00 D4 48 45 20 41 4C 49 45 4E 20 49 53 20 53
000067F0  AB BA BE BB B6 BA AD DF B0 B1 DF B6 AB AC DF B9  |teadier on its f|  54 45 41 44 49 45 52 20 4F 4E 20 49 54 53 20 46
00006800  BA BA AB DF BE B1 BB 72 AC AB AD B0 B1 B8 BA AD  |eet and.stronger|  45 45 54 20 41 4E 44 8D 53 54 52 4F 4E 47 45 52
00006810  DF BD AA AB DF B6 AB DF AC AB B6 B3 B3 DF AD BA  | but it still re|  20 42 55 54 20 49 54 20 53 54 49 4C 4C 20 52 45
00006820  AE AA B6 AD BA AC 72 BE AC AC B6 AC AB BE B1 BC  |quires.assistanc|  51 55 49 52 45 53 8D 41 53 53 49 53 54 41 4E 43
00006830  BA D1 FF 26 B0 AA DF B3 B6 AC AB BA B1 DF AB B0  |e..You listen to|  45 2E 00 D9 4F 55 20 4C 49 53 54 45 4E 20 54 4F
00006840  DF AB B7 BA DF BE B3 B6 BA B1 DF BD AA AB DF B6  | the alien but i|  20 54 48 45 20 41 4C 49 45 4E 20 42 55 54 20 49
00006850  AB DF B0 B1 B3 A6 72 B2 AA B2 BD B3 BA AC DF BE  |t only.mumbles a|  54 20 4F 4E 4C 59 8D 4D 55 4D 42 4C 45 53 20 41
00006860  B1 BB DF A6 B0 AA DF BB B0 DF B1 B0 AB DF AA B1  |nd you do not un|  4E 44 20 59 4F 55 20 44 4F 20 4E 4F 54 20 55 4E
00006870  BB BA AD AC AB BE B1 BB DF A8 B7 BE AB 72 B6 AB  |derstand what.it|  44 45 52 53 54 41 4E 44 20 57 48 41 54 8D 49 54
00006880  DF B6 AC DF AB AD A6 B6 B1 B8 DF AB B0 DF AC BE  | is trying to sa|  20 49 53 20 54 52 59 49 4E 47 20 54 4F 20 53 41
00006890  A6 D1 FF 26 B0 AA DF B7 BA BE AD DF B1 B0 AB B7  |y..You hear noth|  59 2E 00 D9 4F 55 20 48 45 41 52 20 4E 4F 54 48
000068A0  B6 B1 B8 DF B6 B1 AB BA AD BA AC AB B6 B1 B8 D1  |ing interesting.|  49 4E 47 20 49 4E 54 45 52 45 53 54 49 4E 47 2E
000068B0  FF 3E DF AC AB AD BE B1 B8 BA DF B8 AD BA BA B1  |.A strange green|  00 C1 20 53 54 52 41 4E 47 45 20 47 52 45 45 4E
000068C0  DF B8 B3 B0 A8 DF BA B2 B6 B1 BE AB BA AC DF B9  | glow eminates f|  20 47 4C 4F 57 20 45 4D 49 4E 41 54 45 53 20 46
000068D0  AD B0 B2 DF AB B7 BA 72 B1 BA A7 AB DF AD B0 B0  |rom the.next roo|  52 4F 4D 20 54 48 45 8D 4E 45 58 54 20 52 4F 4F
000068E0  B2 D1 FF 3E DF AC AB AD BE B1 B8 BA DF B8 AD BA  |m..A strange gre|  4D 2E 00 C1 20 53 54 52 41 4E 47 45 20 47 52 45
000068F0  BA B1 DF B8 B3 B0 A8 DF BA B2 B6 B1 BE AB BA AC  |en glow eminates|  45 4E 20 47 4C 4F 57 20 45 4D 49 4E 41 54 45 53
00006900  DF B9 AD B0 B2 DF AB B7 BA 72 AD B0 B0 B2 DF B6  | from the.room i|  20 46 52 4F 4D 20 54 48 45 8D 52 4F 4F 4D 20 49
00006910  B1 DF AB B7 BA DF AC B0 AA AB B7 BA AD B3 A6 DF  |n the southerly |  4E 20 54 48 45 20 53 4F 55 54 48 45 52 4C 59 20
00006920  BB B6 AD BA BC AB B6 B0 B1 DF BE B1 BB DF A6 B0  |direction and yo|  44 49 52 45 43 54 49 4F 4E 20 41 4E 44 20 59 4F
00006930  AA 72 B7 BA BE AD DF AB B7 BA DF BE B3 B6 BA B1  |u.hear the alien|  55 8D 48 45 41 52 20 54 48 45 20 41 4C 49 45 4E
00006940  DF B8 AD B0 BE B1 D1 FF 2B B7 BA DF AF BE B1 BA  | groan..The pane|  20 47 52 4F 41 4E 2E 00 D4 48 45 20 50 41 4E 45
00006950  B3 DF B8 B0 BA AC DF AA AF DF B6 AC DF BE DF BC  |l goes up is a c|  4C 20 47 4F 45 53 20 55 50 20 49 53 20 41 20 43
00006960  B3 B0 AA BB DF B0 B9 DF B9 B6 AD BA DF BE B1 BB  |loud of fire and|  4C 4F 55 44 20 4F 46 20 46 49 52 45 20 41 4E 44
00006970  AC B2 B0 B4 BA D1 FF 2B B7 BA AD BA DF B6 AC DF  |smoke..There is |  53 4D 4F 4B 45 2E 00 D4 48 45 52 45 20 49 53 20
00006980  BE DF AC B2 BE B3 B3 DF AC AE AA BE AD BA DF B6  |a small square i|  41 20 53 4D 41 4C 4C 20 53 51 55 41 52 45 20 49
00006990  B1 BB BA B1 AB BE AB B6 B0 B1 72 B6 B1 DF AB B7  |ndentation.in th|  4E 44 45 4E 54 41 54 49 4F 4E 8D 49 4E 20 54 48
000069A0  BA DF BC BA B1 AB BA AD DF B0 B9 DF AB B7 BA DF  |e center of the |  45 20 43 45 4E 54 45 52 20 4F 46 20 54 48 45 20
000069B0  BB B0 B0 AD DF A8 B6 AB B7 DF B9 B0 AA AD DF A9  |door with four v|  44 4F 4F 52 20 57 49 54 48 20 46 4F 55 52 20 56
000069C0  BA AD A6 AC B2 BE B3 B3 DF B7 B0 B3 BA AC DF B6  |erysmall holes i|  45 52 59 53 4D 41 4C 4C 20 48 4F 4C 45 53 20 49
000069D0  B1 DF AB B7 BA DF BC B0 AD B1 BA AD AC DF BE B1  |n the corners an|  4E 20 54 48 45 20 43 4F 52 4E 45 52 53 20 41 4E
000069E0  BB DF B0 B1 BA DF B7 B0 B3 BA 72 B6 B1 DF AB B7  |d one hole.in th|  44 20 4F 4E 45 20 48 4F 4C 45 8D 49 4E 20 54 48
000069F0  BA DF BC BA B1 AB BA AD D1 FF 2B B7 BA DF B0 AA  |e center..The ou|  45 20 43 45 4E 54 45 52 2E 00 D4 48 45 20 4F 55
00006A00  AB B3 B6 B1 BA DF B0 B9 DF AB B7 BA DF AC AE AA  |tline of the squ|  54 4C 49 4E 45 20 4F 46 20 54 48 45 20 53 51 55
00006A10  BE AD BA DF B6 AC DF B8 B3 B0 A8 B6 B1 B8 D1 FF  |are is glowing..|  41 52 45 20 49 53 20 47 4C 4F 57 49 4E 47 2E 00
00006A20  2B B7 BA DF BC AA BD BA DF B9 B6 AB AC DF BA BE  |The cube fits ea|  D4 48 45 20 43 55 42 45 20 46 49 54 53 20 45 41
00006A30  AC B6 B3 A6 DF B6 B1 AB B0 DF AB B7 BA DF AC AE  |sily into the sq|  53 49 4C 59 20 49 4E 54 4F 20 54 48 45 20 53 51
00006A40  AA BE AD BA 72 BE B1 BB DF AB B7 BA DF BB B0 B0  |uare.and the doo|  55 41 52 45 8D 41 4E 44 20 54 48 45 20 44 4F 4F
00006A50  AD DF AC B3 B6 AF AC DF B6 B1 AB B0 DF AB B7 BA  |r slips into the|  52 20 53 4C 49 50 53 20 49 4E 54 4F 20 54 48 45
00006A60  DF B6 B1 AC B6 BB BA DF B0 B9 72 AB B7 BA DF AC  | inside of.the s|  20 49 4E 53 49 44 45 20 4F 46 8D 54 48 45 20 53
00006A70  B7 B6 AF D1 FF 2F AD BE A6 B6 B1 B8 DF BB B0 BA  |hip..Praying doe|  48 49 50 2E 00 D0 52 41 59 49 4E 47 20 44 4F 45
00006A80  AC DF B1 B0 AB DF AC BA BA B2 DF AB B0 DF BB B0  |s not seem to do|  53 20 4E 4F 54 20 53 45 45 4D 20 54 4F 20 44 4F
00006A90  DF BE B1 A6 AB B7 B6 B1 B8 D1 FF 2B B7 BA DF BE  | anything..The a|  20 41 4E 59 54 48 49 4E 47 2E 00 D4 48 45 20 41
00006AA0  B3 B6 BA B1 DF B6 AC DF B1 B0 A8 DF B3 A6 B6 B1  |lien is now lyin|  4C 49 45 4E 20 49 53 20 4E 4F 57 20 4C 59 49 4E
00006AB0  B8 DF B0 B1 DF AB B7 BA DF BC B0 B1 AC B0 B3 BA  |g on the console|  47 20 4F 4E 20 54 48 45 20 43 4F 4E 53 4F 4C 45
00006AC0  72 AC BA BE AB D1 DF 2B B7 BA DF AC BA BE AB DF  |.seat. The seat |  8D 53 45 41 54 2E 20 D4 48 45 20 53 45 41 54 20
00006AD0  BE AA AB B0 B2 BE AB B6 BC BE B3 B3 A6 DF AC AB  |automatically st|  41 55 54 4F 4D 41 54 49 43 41 4C 4C 59 20 53 54
00006AE0  AD BE AF AC 72 AB B7 BA DF BE B3 B6 BA B1 DF BB  |raps.the alien d|  52 41 50 53 8D 54 48 45 20 41 4C 49 45 4E 20 44
00006AF0  B0 A8 B1 D1 FF 2B B7 BA DF B3 BE BC B4 DF B0 B9  |own..The lack of|  4F 57 4E 2E 00 D4 48 45 20 4C 41 43 4B 20 4F 46
00006B00  DF BC B0 B1 AB AD B0 B3 AC DF B0 B1 DF AB B7 BA  | controls on the|  20 43 4F 4E 54 52 4F 4C 53 20 4F 4E 20 54 48 45
00006B10  DF BC B0 B1 AC B0 B3 BA 72 AD BA B9 B3 BA BC AB  | console.reflect|  20 43 4F 4E 53 4F 4C 45 8D 52 45 46 4C 45 43 54
00006B20  AC DF AB B7 BA DF BB BA B8 AD BA BA DF B0 B9 DF  |s the degree of |  53 20 54 48 45 20 44 45 47 52 45 45 20 4F 46 20
00006B30  BE AA AB B0 B2 BE AB B6 B0 B1 DF AB B7 BE AB 72  |automation that.|  41 55 54 4F 4D 41 54 49 4F 4E 20 54 48 41 54 8D
00006B40  B6 AC DF BC B0 B1 AB BE B6 B1 BA BB DF B6 B1 DF  |is contained in |  49 53 20 43 4F 4E 54 41 49 4E 45 44 20 49 4E 20
00006B50  AB B7 B6 AC DF AC B7 B6 AF D1 DF 2B B7 BA AD BA  |this ship. There|  54 48 49 53 20 53 48 49 50 2E 20 D4 48 45 52 45
00006B60  DF BE AD BA DF BE 72 B1 AA B2 BD BA AD DF B0 B9  | are a.number of|  20 41 52 45 20 41 8D 4E 55 4D 42 45 52 20 4F 46
00006B70  DF AC BC AD BA BA B1 AC DF BE B1 BB DF AD BA BE  | screens and rea|  20 53 43 52 45 45 4E 53 20 41 4E 44 20 52 45 41
00006B80  BB B6 B1 B8 AC DF A8 B7 B6 BC B7 DF BE AD BA 72  |dings which are.|  44 49 4E 47 53 20 57 48 49 43 48 20 41 52 45 8D
00006B90  B3 B6 AB DF BD AA AB DF A6 B0 AA DF BC BE B1 B1  |lit but you cann|  4C 49 54 20 42 55 54 20 59 4F 55 20 43 41 4E 4E
00006BA0  B0 AB DF AD BA BE BB DF B0 AD DF B6 B1 AB BA AD  |ot read or inter|  4F 54 20 52 45 41 44 20 4F 52 20 49 4E 54 45 52
00006BB0  AF AD BA AB 72 AB B7 BA B2 D1 FF 37 B0 A8 BA A9  |pret.them..Howev|  50 52 45 54 8D 54 48 45 4D 2E 00 C8 4F 57 45 56
00006BC0  BA AD D3 DF B0 B1 BA DF AC BC AD BA BA B1 DF AB  |er, one screen t|  45 52 2C 20 4F 4E 45 20 53 43 52 45 45 4E 20 54
00006BD0  B7 BE AB DF A6 B0 AA DF BC BE B1 DF AD BA BE BB  |hat you can read|  48 41 54 20 59 4F 55 20 43 41 4E 20 52 45 41 44
00006BE0  FF AD BA B8 B6 AC AB BA AD AC DF AB B7 BA DF B1  |.registers the n|  00 52 45 47 49 53 54 45 52 53 20 54 48 45 20 4E
00006BF0  AA B2 BD BA AD DF CE DF BE B1 BB DF AB B7 BA DF  |umber 1 and the |  55 4D 42 45 52 20 31 20 41 4E 44 20 54 48 45 20
00006C00  AC A6 B2 BD B0 B3 72 BE B3 AF B7 BE D1 FF AD BA  |symbol.alpha..re|  53 59 4D 42 4F 4C 8D 41 4C 50 48 41 2E 00 52 45
00006C10  B8 B6 AC AB BA AD AC DF AB B7 BA DF B1 AA B2 BD  |gisters the numb|  47 49 53 54 45 52 53 20 54 48 45 20 4E 55 4D 42
00006C20  BA AD DF CD DF BE B1 BB DF AB B7 BA DF AC A6 B2  |er 2 and the sym|  45 52 20 32 20 41 4E 44 20 54 48 45 20 53 59 4D
00006C30  BD B0 B3 72 B8 BE B2 B2 BE D1 FF AD BA B8 B6 AC  |bol.gamma..regis|  42 4F 4C 8D 47 41 4D 4D 41 2E 00 52 45 47 49 53
00006C40  AB BA AD AC DF AB B7 BA DF B1 AA B2 BD BA AD DF  |ters the number |  54 45 52 53 20 54 48 45 20 4E 55 4D 42 45 52 20
00006C50  CC DF BE B1 BB DF AB B7 BA DF AC A6 B2 BD B0 B3  |3 and the symbol|  33 20 41 4E 44 20 54 48 45 20 53 59 4D 42 4F 4C
00006C60  72 AF B7 B6 D1 FF AD BA B8 B6 AC AB BA AD AC DF  |.phi..registers |  8D 50 48 49 2E 00 52 45 47 49 53 54 45 52 53 20
00006C70  AB B7 BA DF B1 AA B2 BD BA AD DF CB DF BE B1 BB  |the number 4 and|  54 48 45 20 4E 55 4D 42 45 52 20 34 20 41 4E 44
00006C80  DF AB B7 BA DF AC A6 B2 BD B0 B3 72 AB B7 BA AB  | the symbol.thet|  20 54 48 45 20 53 59 4D 42 4F 4C 8D 54 48 45 54
00006C90  BE D1 FF 26 B0 AA DF B1 B0 AB B6 BC BA DF AB B7  |a..You notice th|  41 2E 00 D9 4F 55 20 4E 4F 54 49 43 45 20 54 48
00006CA0  BE AB DF B0 B1 BA DF B0 B9 DF AB B7 BA DF AC BC  |at one of the sc|  41 54 20 4F 4E 45 20 4F 46 20 54 48 45 20 53 43
00006CB0  AD BA BA B1 AC DF B6 AC 72 BD B3 BE B1 B4 D1 FF  |reens is.blank..|  52 45 45 4E 53 20 49 53 8D 42 4C 41 4E 4B 2E 00
00006CC0  2B B7 BA AD BA DF B6 AC DF BE DF BB B0 B0 AD DF  |There is a door |  D4 48 45 52 45 20 49 53 20 41 20 44 4F 4F 52 20
00006CD0  B6 B1 DF AB B7 BA DF A8 BE A6 D1 DF 3B B0 B1 D8  |in the way. Don'|  49 4E 20 54 48 45 20 57 41 59 2E 20 C4 4F 4E 27
00006CE0  AB DF A6 B0 AA 72 AB B7 B6 B1 B4 DF AB B7 BE AB  |t you.think that|  54 20 59 4F 55 8D 54 48 49 4E 4B 20 54 48 41 54
00006CF0  DF A6 B0 AA DF AC B7 B0 AA B3 BB DF B0 AF BA B1  | you should open|  20 59 4F 55 20 53 48 4F 55 4C 44 20 4F 50 45 4E
00006D00  DF B6 AB DF B9 B6 AD AC AB C0 FF 3E AC DF A6 B0  | it first?.As yo|  20 49 54 20 46 49 52 53 54 3F 00 C1 53 20 59 4F
00006D10  AA DF AC B6 AB DF B0 B1 DF AB B7 BA DF AD BA B2  |u sit on the rem|  55 20 53 49 54 20 4F 4E 20 54 48 45 20 52 45 4D
00006D20  BE B6 B1 B6 B1 B8 DF AC BA BE AB D3 DF AB B7 BA  |aining seat, the|  41 49 4E 49 4E 47 20 53 45 41 54 2C 20 54 48 45
00006D30  72 AC BA BE AB DF AC AB AD BE AF AC DF A6 B0 AA  |.seat straps you|  8D 53 45 41 54 20 53 54 52 41 50 53 20 59 4F 55
00006D40  DF B6 B1 D3 DF AB B7 BA DF BB B0 B0 AD DF BC B3  | in, the door cl|  20 49 4E 2C 20 54 48 45 20 44 4F 4F 52 20 43 4C
00006D50  B0 AC BA AC DF BE B1 BB 72 AB B7 BA DF AC B7 B6  |oses and.the shi|  4F 53 45 53 20 41 4E 44 8D 54 48 45 20 53 48 49
00006D60  AF DF BD BA B8 B6 B1 AC DF AB B0 DF AD B6 AC BA  |p begins to rise|  50 20 42 45 47 49 4E 53 20 54 4F 20 52 49 53 45
00006D70  DF B0 AA AB DF AB B7 AD B0 AA B8 B7 DF AB B7 BA  | out through the|  20 4F 55 54 20 54 48 52 4F 55 47 48 20 54 48 45
00006D80  72 B0 AF BA B1 DF AD B0 B0 B9 DF BE B1 BB DF B6  |.open roof and i|  8D 4F 50 45 4E 20 52 4F 4F 46 20 41 4E 44 20 49
00006D90  B1 AB B0 DF AC AF BE BC BA D1 FF 39 B0 AD DF AC  |nto space..For s|  4E 54 4F 20 53 50 41 43 45 2E 00 C6 4F 52 20 53
00006DA0  B0 B2 BA DF AD BA BE AC B0 B1 D3 DF A6 B0 AA DF  |ome reason, you |  4F 4D 45 20 52 45 41 53 4F 4E 2C 20 59 4F 55 20
00006DB0  AC BA BA B2 DF AB B0 DF BD BA DF AA B1 BE BD B3  |seem to be unabl|  53 45 45 4D 20 54 4F 20 42 45 20 55 4E 41 42 4C
00006DC0  BA 72 AB B0 DF AC B6 AB DF B0 B1 DF AB B7 BA DF  |e.to sit on the |  45 8D 54 4F 20 53 49 54 20 4F 4E 20 54 48 45 20
00006DD0  AC BA BE AB D1 FF 2C B6 B1 BC BA DF AB B7 BA DF  |seat..Since the |  53 45 41 54 2E 00 D3 49 4E 43 45 20 54 48 45 20
00006DE0  BE B3 B6 BA B1 DF A8 BE AC DF B1 B0 AB DF AC BA  |alien was not se|  41 4C 49 45 4E 20 57 41 53 20 4E 4F 54 20 53 45
00006DF0  BE AB BA BB D3 DF B6 AB 72 A8 BE AC DF BD B0 AA  |ated, it.was bou|  41 54 45 44 2C 20 49 54 8D 57 41 53 20 42 4F 55
00006E00  B1 BC BA BB DF BE AD B0 AA B1 BB DF BE B1 BB DF  |nced around and |  4E 43 45 44 20 41 52 4F 55 4E 44 20 41 4E 44 20
00006E10  B6 AB DF BB B6 BA BB D1 DF 26 B0 AA 72 BB B6 BA  |it died. You.die|  49 54 20 44 49 45 44 2E 20 D9 4F 55 8D 44 49 45
00006E20  DF B9 AD B0 B2 DF AB B7 BA DF AF AA B1 B8 BA B1  | from the pungen|  20 46 52 4F 4D 20 54 48 45 20 50 55 4E 47 45 4E
00006E30  AB DF B8 BE AC DF AB B7 BE AB DF A8 BE AC 72 AD  |t gas that was.r|  54 20 47 41 53 20 54 48 41 54 20 57 41 53 8D 52
00006E40  BA B3 BA BE AC BA BB DF BD A6 DF AB B7 BA DF BE  |eleased by the a|  45 4C 45 41 53 45 44 20 42 59 20 54 48 45 20 41
00006E50  B3 B6 BA B1 DF BE AC DF B6 AB DF BB B6 BA BB D1  |lien as it died.|  4C 49 45 4E 20 41 53 20 49 54 20 44 49 45 44 2E
00006E60  FF 2B B7 BA DF BE B3 B6 BA B1 DF B6 AC DF BD AD  |.The alien is br|  00 D4 48 45 20 41 4C 49 45 4E 20 49 53 20 42 52
00006E70  BA BE AB B7 B6 B1 B8 DF AC AB BA BE BB B6 BA AD  |eathing steadier|  45 41 54 48 49 4E 47 20 53 54 45 41 44 49 45 52
00006E80  DF BE B1 BB 72 BA BE AC B6 BA AD DF B1 B0 A8 D1  | and.easier now.|  20 41 4E 44 8D 45 41 53 49 45 52 20 4E 4F 57 2E
00006E90  FF 2B B7 BA DF BE B6 AD DF B6 AC DF BC B7 BE B1  |.The air is chan|  00 D4 48 45 20 41 49 52 20 49 53 20 43 48 41 4E
00006EA0  B8 B6 B1 B8 DF BE B1 BB DF A6 B0 AA DF BE AD BA  |ging and you are|  47 49 4E 47 20 41 4E 44 20 59 4F 55 20 41 52 45
00006EB0  DF B1 B0 AB 72 BC B0 B2 AF B3 BA AB BA B3 A6 DF  | not.completely |  20 4E 4F 54 8D 43 4F 4D 50 4C 45 54 45 4C 59 20
00006EC0  AF AD B0 AB BA BC AB BA BB D1 DF 26 B0 AA DF BE  |protected. You a|  50 52 4F 54 45 43 54 45 44 2E 20 D9 4F 55 20 41
00006ED0  AD BA DF B7 BE A9 B6 B1 B8 72 AB AD B0 AA BD B3  |re having.troubl|  52 45 20 48 41 56 49 4E 47 8D 54 52 4F 55 42 4C
00006EE0  BA DF BD AD BA BE AB B7 B6 B1 B8 DF BE B1 BB DF  |e breathing and |  45 20 42 52 45 41 54 48 49 4E 47 20 41 4E 44 20
00006EF0  A6 B0 AA DF BB B6 BA DF B0 B9 DF B8 BE AC 72 AF  |you die of gas.p|  59 4F 55 20 44 49 45 20 4F 46 20 47 41 53 8D 50
00006F00  B0 B6 AC B0 B1 B6 B1 B8 D1 FF 2B B7 BA DF BE B6  |oisoning..The ai|  4F 49 53 4F 4E 49 4E 47 2E 00 D4 48 45 20 41 49
00006F10  AD DF B6 AC DF BC B7 BE B1 B8 B6 B1 B8 DF BD AA  |r is changing bu|  52 20 49 53 20 43 48 41 4E 47 49 4E 47 20 42 55
00006F20  AB DF A6 B0 AA DF BE AD BA 72 AF AD B0 AB BA BC  |t you are.protec|  54 20 59 4F 55 20 41 52 45 8D 50 52 4F 54 45 43
00006F30  AB BA BB DF BD A6 DF A6 B0 AA AD DF AC AA B6 AB  |ted by your suit|  54 45 44 20 42 59 20 59 4F 55 52 20 53 55 49 54
00006F40  D1 FF 2B B7 BA DF BC B0 AA AD AC BA DF AB B7 BE  |..The course tha|  2E 00 D4 48 45 20 43 4F 55 52 53 45 20 54 48 41
00006F50  AB DF A6 B0 AA DF BC B7 B0 AC BA DF B6 AC DF AB  |t you chose is t|  54 20 59 4F 55 20 43 48 4F 53 45 20 49 53 20 54
00006F60  BE B4 B6 B1 B8 DF A6 B0 AA 72 BD B0 AB B7 DF BB  |aking you.both d|  41 4B 49 4E 47 20 59 4F 55 8D 42 4F 54 48 20 44
00006F70  B6 AD BA BC AB B3 A6 DF B6 B1 AB B0 DF AB B7 BA  |irectly into the|  49 52 45 43 54 4C 59 20 49 4E 54 4F 20 54 48 45
00006F80  DF AC AA B1 DE DF 26 B0 AA DF BD B0 AB B7 72 BD  | sun! You both.b|  20 53 55 4E 21 20 D9 4F 55 20 42 4F 54 48 8D 42
00006F90  AA AD B1 DF AA AF DF B6 B1 DF AB B7 BA DF AC BA  |urn up in the se|  55 52 4E 20 55 50 20 49 4E 20 54 48 45 20 53 45
00006FA0  BE AD B6 B1 B8 DF B7 BA BE AB D1 FF 72 DF DF DF  |aring heat...   |  41 52 49 4E 47 20 48 45 41 54 2E 00 8D 20 20 20
00006FB0  DF DF DF DF DF DF ED 3C 30 31 38 2D 3E 2B 2A 33  |      .CONGRATUL|  20 20 20 20 20 20 12 C3 CF CE C7 D2 C1 D4 D5 CC
00006FC0  3E 2B 36 30 31 2C DE DE DE DE 6D 72 72 26 B0 AA  |ATIONS!!!!...You|  C1 D4 C9 CF CE D3 21 21 21 21 92 8D 8D D9 4F 55
00006FD0  DF B7 BE A9 BA DF AC BE A9 BA BB DF AB B7 BA DF  | have saved the |  20 48 41 56 45 20 53 41 56 45 44 20 54 48 45 20
00006FE0  BE B3 B6 BA B1 D1 DF 2B B7 BA DF BE B3 B6 BA B1  |alien. The alien|  41 4C 49 45 4E 2E 20 D4 48 45 20 41 4C 49 45 4E
00006FF0  72 A8 B0 AA B3 BB DF B7 BE A9 BA DF BB B6 BA BB  |.would have died|  8D 57 4F 55 4C 44 20 48 41 56 45 20 44 49 45 44
00007000  DF B6 B9 DF B6 AB DF B7 BE BB DF AB B0 DF AC AB  | if it had to st|  20 49 46 20 49 54 20 48 41 44 20 54 4F 20 53 54
00007010  BE A6 DF B0 B1 72 AB B7 BA DF BA BE AD AB B7 DF  |ay on.the earth |  41 59 20 4F 4E 8D 54 48 45 20 45 41 52 54 48 20
00007020  B2 AA BC B7 DF B3 B0 B1 B8 BA AD D1 DF 2B B7 BA  |much longer. The|  4D 55 43 48 20 4C 4F 4E 47 45 52 2E 20 D4 48 45
00007030  DF AC B7 B6 AF DF B6 AC DF B1 B0 A8 72 B7 BA BE  | ship is now.hea|  20 53 48 49 50 20 49 53 20 4E 4F 57 8D 48 45 41
00007040  BB B6 B1 B8 DF BB B6 AD BA BC AB B3 A6 DF AB B0  |ding directly to|  44 49 4E 47 20 44 49 52 45 43 54 4C 59 20 54 4F
00007050  DF AB B7 BA DF BE B3 B6 BA B1 D8 AC DF B7 B0 B2  | the alien's hom|  20 54 48 45 20 41 4C 49 45 4E 27 53 20 48 4F 4D
00007060  BA 72 AF B3 BE B1 BA AB D1 72 72 2C B0 B2 BA B7  |e.planet...Someh|  45 8D 50 4C 41 4E 45 54 2E 8D 8D D3 4F 4D 45 48
00007070  B0 A8 D3 DF AB B7 BA DF AB AD B6 AF DF B0 B1 B3  |ow, the trip onl|  4F 57 2C 20 54 48 45 20 54 52 49 50 20 4F 4E 4C
00007080  A6 DF B3 BE AC AB AC DF BE DF B2 B0 B2 BA B1 AB  |y lasts a moment|  59 20 4C 41 53 54 53 20 41 20 4D 4F 4D 45 4E 54
00007090  DF B6 B1 A6 B0 AA AD DF B2 B6 B1 BB DF BD AA AB  | inyour mind but|  20 49 4E 59 4F 55 52 20 4D 49 4E 44 20 42 55 54
000070A0  DF A6 B0 AA DF B4 B1 B0 A8 DF AB B7 BE AB DF A6  | you know that y|  20 59 4F 55 20 4B 4E 4F 57 20 54 48 41 54 20 59
000070B0  B0 AA DF B7 BE A9 BA 72 AB AD BE A9 BA B3 B3 BA  |ou have.travelle|  4F 55 20 48 41 56 45 8D 54 52 41 56 45 4C 4C 45
000070C0  BB DF CD CF D1 C8 DF B3 B6 B8 B7 AB DF A6 BA BE  |d 20.7 light yea|  44 20 32 30 2E 37 20 4C 49 47 48 54 20 59 45 41
000070D0  AD AC D1 DF 2B B7 BA DF AF B3 BE B1 BA AB 72 B6  |rs. The planet.i|  52 53 2E 20 D4 48 45 20 50 4C 41 4E 45 54 8D 49
000070E0  AC DF B0 A9 BA AD B5 B0 A6 BA BB DF BD A6 DF AB  |s overjoyed by t|  53 20 4F 56 45 52 4A 4F 59 45 44 20 42 59 20 54
000070F0  B7 BA DF BE AD AD B6 A9 BE B3 DF B0 B9 DF AB B7  |he arrival of th|  48 45 20 41 52 52 49 56 41 4C 20 4F 46 20 54 48
00007100  BA DF BE B3 B6 BA B1 A8 B7 B6 BC B7 DF A6 B0 AA  |e alienwhich you|  45 20 41 4C 49 45 4E 57 48 49 43 48 20 59 4F 55
00007110  DF B9 B6 B1 BB DF B0 AA AB DF B6 AC DF BE B1 DF  | find out is an |  20 46 49 4E 44 20 4F 55 54 20 49 53 20 41 4E 20
00007120  B6 B2 AF B0 AD AB BE B1 AB DF BE B1 BB 72 A9 BA  |important and.ve|  49 4D 50 4F 52 54 41 4E 54 20 41 4E 44 8D 56 45
00007130  AD A6 DF B6 B1 AB BA B3 B3 B6 B8 BA B1 AB DF AF  |ry intelligent p|  52 59 20 49 4E 54 45 4C 4C 49 47 45 4E 54 20 50
00007140  B7 A6 AC B6 BC B6 AC AB D1 72 72 2B B7 BA DF B7  |hysicist...The h|  48 59 53 49 43 49 53 54 2E 8D 8D D4 48 45 20 48
00007150  B6 B8 B7 DF BC B0 AA B1 BC B6 B3 DF B8 B6 A9 BA  |igh council give|  49 47 48 20 43 4F 55 4E 43 49 4C 20 47 49 56 45
00007160  AC DF A6 B0 AA DF AB B7 BA B6 AD DF B7 B6 B8 B7  |s you their high|  53 20 59 4F 55 20 54 48 45 49 52 20 48 49 47 48
00007170  BA AC AB B7 B0 B1 B0 AA AD DF D7 AB B7 BA DF AF  |esthonour (the p|  45 53 54 48 4F 4E 4F 55 52 20 28 54 48 45 20 50
00007180  B3 BE AB B6 B1 AA B2 DF 3E A5 AB BA BC DF 3C BE  |latinum Aztec Ca|  4C 41 54 49 4E 55 4D 20 C1 5A 54 45 43 20 C3 41
00007190  B3 BA B1 BB BE AD D6 DF BE B1 BB 72 B8 B6 A9 BA  |lendar) and.give|  4C 45 4E 44 41 52 29 20 41 4E 44 8D 47 49 56 45
000071A0  DF A6 B0 AA DF BE DF AF B0 AC B6 AB B6 B0 B1 DF  | you a position |  20 59 4F 55 20 41 20 50 4F 53 49 54 49 4F 4E 20
000071B0  B0 B1 DF AB B7 BA DF BC B0 AA B1 BC B6 B3 D1 72  |on the council..|  4F 4E 20 54 48 45 20 43 4F 55 4E 43 49 4C 2E 8D
000071C0  72 26 B0 AA DF B3 B6 A9 BA DF B3 B0 B1 B8 DF BE  |.You live long a|  8D D9 4F 55 20 4C 49 56 45 20 4C 4F 4E 47 20 41
000071D0  B1 BB DF AF AD B0 AC AF BA AD D1 FF 2B B7 BA AD  |nd prosper..Ther|  4E 44 20 50 52 4F 53 50 45 52 2E 00 D4 48 45 52
000071E0  BA DF B6 AC DF BE DF B3 BE AD B8 BA DF AC B3 BE  |e is a large sla|  45 20 49 53 20 41 20 4C 41 52 47 45 20 53 4C 41
000071F0  BD DF B0 B9 DF AC AB B0 B1 BA DF B6 B1 DF AB B7  |b of stone in th|  42 20 4F 46 20 53 54 4F 4E 45 20 49 4E 20 54 48
00007200  BA 72 A8 BE A6 D1 FF 2B B7 BA DF AC AB B0 B1 BA  |e.way..The stone|  45 8D 57 41 59 2E 00 D4 48 45 20 53 54 4F 4E 45
00007210  DF B9 B6 AB AC DF AF BA AD B9 BA BC AB B3 A6 DF  | fits perfectly |  20 46 49 54 53 20 50 45 52 46 45 43 54 4C 59 20
00007220  B6 B1 AB B0 DF AB B7 BA 72 AD B0 AA B1 BB DF AF  |into the.round p|  49 4E 54 4F 20 54 48 45 8D 52 4F 55 4E 44 20 50
00007230  BE AC AC BE B8 BA A8 BE A6 D1 DF 2B B7 BA AD BA  |assageway. There|  41 53 53 41 47 45 57 41 59 2E 20 D4 48 45 52 45
00007240  DF B6 AC DF B1 B0 DF A8 BE A6 DF AB B0 72 AF AD  | is no way to.pr|  20 49 53 20 4E 4F 20 57 41 59 20 54 4F 8D 50 52
00007250  A6 DF B6 AB DF B3 B0 B0 AC BA D1 FF 26 B0 AA DF  |y it loose..You |  59 20 49 54 20 4C 4F 4F 53 45 2E 00 D9 4F 55 20
00007260  BC B3 B6 B2 BD DF AB B7 BA DF AC AB BE B6 AD A8  |climb the stairw|  43 4C 49 4D 42 20 54 48 45 20 53 54 41 49 52 57
00007270  BE A6 DF BE DF AC B7 B0 AD AB DF A8 BE A6 DF BD  |ay a short way b|  41 59 20 41 20 53 48 4F 52 54 20 57 41 59 20 42
00007280  AA AB 72 B9 B6 B1 BB DF AB B7 BE AB DF B6 AB DF  |ut.find that it |  55 54 8D 46 49 4E 44 20 54 48 41 54 20 49 54 20
00007290  BA B1 BB AC DF BE B1 BB DF A6 B0 AA DF AD BA AB  |ends and you ret|  45 4E 44 53 20 41 4E 44 20 59 4F 55 20 52 45 54
000072A0  AA AD B1 DF AB B0 DF AB B7 BA 72 BD B0 AB AB B0  |urn to the.botto|  55 52 4E 20 54 4F 20 54 48 45 8D 42 4F 54 54 4F
000072B0  B2 DF BE B8 BE B6 B1 D1 FF 33 BE AB B6 B1 DF 3E  |m again..Latin A|  4D 20 41 47 41 49 4E 2E 00 CC 41 54 49 4E 20 C1
000072C0  B2 BA AD B6 BC BE DF AC BA BA B2 AC DF AB B0 DF  |merica seems to |  4D 45 52 49 43 41 20 53 45 45 4D 53 20 54 4F 20
000072D0  B7 BE A9 BA DF B2 B0 AD BA DF B0 B9 DF AB B7 BA  |have more of the|  48 41 56 45 20 4D 4F 52 45 20 4F 46 20 54 48 45
000072E0  72 A6 BA B3 B3 B0 A8 DF BE B1 BB DF B8 AD BA BA  |.yellow and gree|  8D 59 45 4C 4C 4F 57 20 41 4E 44 20 47 52 45 45
000072F0  B1 DF B3 B6 B8 B7 AB AC D1 DF 36 B1 DF B9 BE BC  |n lights. In fac|  4E 20 4C 49 47 48 54 53 2E 20 C9 4E 20 46 41 43
00007300  AB D3 DF B0 B1 BA 72 B0 B9 DF AB B7 BA DF B8 AD  |t, one.of the gr|  54 2C 20 4F 4E 45 8D 4F 46 20 54 48 45 20 47 52
00007310  BA BA B1 DF B3 B6 B8 B7 AB AC DF B6 AC DF B6 B1  |een lights is in|  45 45 4E 20 4C 49 47 48 54 53 20 49 53 20 49 4E
00007320  DF AB B7 BA DF B2 B6 BB BB B3 BA DF B0 B9 72 AB  | the middle of.t|  20 54 48 45 20 4D 49 44 44 4C 45 20 4F 46 8D 54
00007330  B7 BA DF 32 BA A7 B6 BC BE B1 DF B5 AA B1 B8 B3  |he Mexican jungl|  48 45 20 CD 45 58 49 43 41 4E 20 4A 55 4E 47 4C
00007340  BA D1 DF 36 B1 DF B0 AB B7 BA AD DF A8 B0 AD BB  |e. In other word|  45 2E 20 C9 4E 20 4F 54 48 45 52 20 57 4F 52 44
00007350  AC D3 72 AD B6 B8 B7 AB DF B7 BA AD BA DE FF 2B  |s,.right here!.T|  53 2C 8D 52 49 47 48 54 20 48 45 52 45 21 00 D4
00007360  B7 BA DF BE B3 AB BE AD DF B6 AC DF BC B0 A9 BA  |he altar is cove|  48 45 20 41 4C 54 41 52 20 49 53 20 43 4F 56 45
00007370  AD BA BB DF A8 B6 AB B7 DF B9 AD BA AC B7 DF BE  |red with fresh a|  52 45 44 20 57 49 54 48 20 46 52 45 53 48 20 41
00007380  B1 BB DF B0 B3 BB 72 BB AD B6 BA BB DF AA AF DF  |nd old.dried up |  4E 44 20 4F 4C 44 8D 44 52 49 45 44 20 55 50 20
00007390  BD B3 B0 B0 BB D1 DF 3E AF AF BE AD BA B1 AB B3  |blood. Apparentl|  42 4C 4F 4F 44 2E 20 C1 50 50 41 52 45 4E 54 4C
000073A0  A6 D3 DF AB B7 BA DF B1 BE AB B6 A9 BA AC AC AB  |y, the nativesst|  59 2C 20 54 48 45 20 4E 41 54 49 56 45 53 53 54
000073B0  B6 B3 B3 DF AC BE BC AD B6 B9 B6 BC BA DF B3 B6  |ill sacrifice li|  49 4C 4C 20 53 41 43 52 49 46 49 43 45 20 4C 49
000073C0  A9 B6 B1 B8 DF AB B7 B6 B1 B8 AC D1 DF 3D BA DF  |ving things. Be |  56 49 4E 47 20 54 48 49 4E 47 53 2E 20 C2 45 20
000073D0  A9 BA AD A6 72 BC BE AD BA B9 AA B3 D1 FF 2B B7  |very.careful..Th|  56 45 52 59 8D 43 41 52 45 46 55 4C 2E 00 D4 48
000073E0  BA DF AC B4 BA B3 BA AB B0 B1 DF B6 AC DF BB AD  |e skeleton is dr|  45 20 53 4B 45 4C 45 54 4F 4E 20 49 53 20 44 52
000073F0  BA AC AC BA BB DF AC B6 B2 B6 B3 BE AD DF AB B0  |essed similar to|  45 53 53 45 44 20 53 49 4D 49 4C 41 52 20 54 4F
00007400  72 A6 B0 AA AD AC BA B3 B9 DF BA A7 BC BA AF AB  |.yourself except|  8D 59 4F 55 52 53 45 4C 46 20 45 58 43 45 50 54
00007410  DF AB B7 BE AB DF B6 AB AC DF BC B3 B0 AB B7 BA  | that its clothe|  20 54 48 41 54 20 49 54 53 20 43 4C 4F 54 48 45
00007420  AC DF BE AD BA 72 AB B0 AD B1 DF BE B1 BB DF AB  |s are.torn and t|  53 20 41 52 45 8D 54 4F 52 4E 20 41 4E 44 20 54
00007430  BE AB AB BA AD BA BB D1 FF 36 B9 DF A6 B0 AA DF  |attered..If you |  41 54 54 45 52 45 44 2E 00 C9 46 20 59 4F 55 20
00007440  B2 B0 A9 BA DF BE AD B0 AA B1 BB DF B6 B1 DF AB  |move around in t|  4D 4F 56 45 20 41 52 4F 55 4E 44 20 49 4E 20 54
00007450  B7 BA DF BB BE AD B4 D3 DF A6 B0 AA D8 B3 B3 72  |he dark, you'll.|  48 45 20 44 41 52 4B 2C 20 59 4F 55 27 4C 4C 8D
00007460  AF AD B0 BD BE BD B3 A6 DF B9 BE B3 B3 DF B6 B1  |probably fall in|  50 52 4F 42 41 42 4C 59 20 46 41 4C 4C 20 49 4E
00007470  AB B0 DF BE DF B7 B0 B3 BA D1 FF 26 B0 AA DF AC  |to a hole..You s|  54 4F 20 41 20 48 4F 4C 45 2E 00 D9 4F 55 20 53
00007480  AB AA B2 BD B3 BA DF B6 B1 DF AB B7 BA DF BB BE  |tumble in the da|  54 55 4D 42 4C 45 20 49 4E 20 54 48 45 20 44 41
00007490  AD B4 DF BE B1 BB DF B9 BE B3 B3 DF AB B7 AD B0  |rk and fall thro|  52 4B 20 41 4E 44 20 46 41 4C 4C 20 54 48 52 4F
000074A0  AA B8 B7 AB B7 BA DF B8 AD B0 AA B1 BB DF A8 B7  |ughthe ground wh|  55 47 48 54 48 45 20 47 52 4F 55 4E 44 20 57 48
000074B0  BA AD BA DF BE DF B7 B0 B3 BA DF B7 BE AC DF B9  |ere a hole has f|  45 52 45 20 41 20 48 4F 4C 45 20 48 41 53 20 46
000074C0  B0 AD B2 BA BB D1 72 72 26 B0 AA D8 AD BA DF BB  |ormed...You're d|  4F 52 4D 45 44 2E 8D 8D D9 4F 55 27 52 45 20 44
000074D0  BA BE BB D1 FF 26 B0 AA DF A8 B0 AA B3 BB DF B7  |ead..You would h|  45 41 44 2E 00 D9 4F 55 20 57 4F 55 4C 44 20 48
000074E0  BE A9 BA DF AB B0 DF AC B7 AD B6 B1 B4 DF BE B1  |ave to shrink an|  41 56 45 20 54 4F 20 53 48 52 49 4E 4B 20 41 4E
000074F0  DF BE A8 B9 AA B3 DF B3 B0 AB DF AB B0 B9 B6 AB  | awful lot tofit|  20 41 57 46 55 4C 20 4C 4F 54 20 54 4F 46 49 54
00007500  DF B6 B1 AB B0 DF AB B7 BE AB DF B7 B0 B3 BA D1  | into that hole.|  20 49 4E 54 4F 20 54 48 41 54 20 48 4F 4C 45 2E
00007510  FF 2B B7 BA DF B8 BE B2 BA DF BB BA AC BC AD B6  |.The game descri|  00 D4 48 45 20 47 41 4D 45 20 44 45 53 43 52 49
00007520  BD BA AC DF B2 AA BC B7 DF B2 B0 AD BA DF AB B7  |bes much more th|  42 45 53 20 4D 55 43 48 20 4D 4F 52 45 20 54 48
00007530  BE B1 DF B6 AB 72 AA B1 BB BA AD AC AB BE B1 BB  |an it.understand|  41 4E 20 49 54 8D 55 4E 44 45 52 53 54 41 4E 44
00007540  AC D1 DF 36 B9 DF A6 B0 AA DF BC BE B1 B1 B0 AB  |s. If you cannot|  53 2E 20 C9 46 20 59 4F 55 20 43 41 4E 4E 4F 54
00007550  DF AC BA BA B2 DF AB B0 72 B2 BE B1 B6 AF AA B3  | seem to.manipul|  20 53 45 45 4D 20 54 4F 8D 4D 41 4E 49 50 55 4C
00007560  BE AB BA DF BE B1 DF B0 BD B5 BA BC AB D3 DF B6  |ate an object, i|  41 54 45 20 41 4E 20 4F 42 4A 45 43 54 2C 20 49
00007570  AB DF B6 AC DF AF AD B0 BD BE BD B3 A6 72 AA B1  |t is probably.un|  54 20 49 53 20 50 52 4F 42 41 42 4C 59 8D 55 4E
00007580  B6 B2 AF B0 AD AB BE B1 AB DF BE B1 BB DF BC BE  |important and ca|  49 4D 50 4F 52 54 41 4E 54 20 41 4E 44 20 43 41
00007590  B1 DF BD BA DF B6 B8 B1 B0 AD BA BB D1 DF 2B AD  |n be ignored. Tr|  4E 20 42 45 20 49 47 4E 4F 52 45 44 2E 20 D4 52
000075A0  A6 DF AB B0 72 BA A7 BE B2 B6 B1 BA DF BE AC DF  |y to.examine as |  59 20 54 4F 8D 45 58 41 4D 49 4E 45 20 41 53 20
000075B0  B2 BE B1 A6 DF B0 BD B5 BA BC AB AC DF BE AC DF  |many objects as |  4D 41 4E 59 20 4F 42 4A 45 43 54 53 20 41 53 20
000075C0  AF B0 AC AC B6 BD B3 BA D3 DF AB B7 BA BA A7 AF  |possible, theexp|  50 4F 53 53 49 42 4C 45 2C 20 54 48 45 45 58 50
000075D0  B3 BE B1 BE AB B6 B0 B1 AC DF B2 BE A6 DF BC B0  |lanations may co|  4C 41 4E 41 54 49 4F 4E 53 20 4D 41 59 20 43 4F
000075E0  B1 AB BE B6 B1 DF AA AC BA B9 AA B3 DF B7 B6 B1  |ntain useful hin|  4E 54 41 49 4E 20 55 53 45 46 55 4C 20 48 49 4E
000075F0  AB AC D1 72 72 28 B7 B6 B3 BA DF B0 B1 DF BE B1  |ts...While on an|  54 53 2E 8D 8D D7 48 49 4C 45 20 4F 4E 20 41 4E
00007600  DF BE AD BC B7 BA B0 B3 B0 B8 B6 BC BE B3 DF BA  | archeological e|  20 41 52 43 48 45 4F 4C 4F 47 49 43 41 4C 20 45
00007610  A7 AF BA BB B6 AB B6 B0 B1 DF AB B0 72 BA A7 AF  |xpedition to.exp|  58 50 45 44 49 54 49 4F 4E 20 54 4F 8D 45 58 50
00007620  B3 B0 AD BA DF BE DF AF AD BA A9 B6 B0 AA AC B3  |lore a previousl|  4C 4F 52 45 20 41 20 50 52 45 56 49 4F 55 53 4C
00007630  A6 DF AA B1 BC B7 BE AD AB BA BB DF BE AD BA BE  |y uncharted area|  59 20 55 4E 43 48 41 52 54 45 44 20 41 52 45 41
00007640  DF B0 B9 72 AB B7 BA DF 32 BA A7 B6 BC BE B1 DF  | of.the Mexican |  20 4F 46 8D 54 48 45 20 CD 45 58 49 43 41 4E 20
00007650  B5 AA B1 B8 B3 BA D3 DF A6 B0 AA DF B9 B6 B1 BB  |jungle, you find|  4A 55 4E 47 4C 45 2C 20 59 4F 55 20 46 49 4E 44
00007660  DF A8 B7 BE AB DF BC B0 AA B3 BB 72 BD BA DF BB  | what could.be d|  20 57 48 41 54 20 43 4F 55 4C 44 8D 42 45 20 44
00007670  B6 AD BA BC AB DF BB BA AC BC BA B1 BB BE B1 AB  |irect descendant|  49 52 45 43 54 20 44 45 53 43 45 4E 44 41 4E 54
00007680  AC DF B0 B9 DF AB B7 BA DF BE B1 BC B6 BA B1 AB  |s of the ancient|  53 20 4F 46 20 54 48 45 20 41 4E 43 49 45 4E 54
00007690  72 3E A5 AB BA BC AC D1 DF 2B B7 BA DF BB BA AC  |.Aztecs. The des|  8D C1 5A 54 45 43 53 2E 20 D4 48 45 20 44 45 53
000076A0  BC BA B1 BB BE B1 AB AC DF B2 B6 AC AB BE B4 BA  |cendants mistake|  43 45 4E 44 41 4E 54 53 20 4D 49 53 54 41 4B 45
000076B0  DF A6 B0 AA DF B9 B0 AD 72 AB B7 BA DF AC BA BC  | you for.the sec|  20 59 4F 55 20 46 4F 52 8D 54 48 45 20 53 45 43
000076C0  B0 B1 BB DF BC B0 B2 B6 B1 B8 DF B0 B9 DF AB B7  |ond coming of th|  4F 4E 44 20 43 4F 4D 49 4E 47 20 4F 46 20 54 48
000076D0  BA DF B8 B0 BB AC DF BE B1 BB DF AB BE B4 BA 72  |e gods and take.|  45 20 47 4F 44 53 20 41 4E 44 20 54 41 4B 45 8D
000076E0  A6 B0 AA DF AB B0 DF AB B7 BA DF 2F A6 AD BE B2  |you to the Pyram|  59 4F 55 20 54 4F 20 54 48 45 20 D0 59 52 41 4D
000076F0  B6 BB DF B0 B9 5F 33 B6 B8 B7 AB DF A8 B7 BA AD  |id of.Light wher|  49 44 20 4F 46 A0 CC 49 47 48 54 20 57 48 45 52
00007700  BA DF AB B7 BA B6 AD 72 B3 BA B8 BA B1 BB DF AC  |e their.legend s|  45 20 54 48 45 49 52 8D 4C 45 47 45 4E 44 20 53
00007710  AB BE AB BA AC DF AB B7 BE AB DF AB B7 BA DF B8  |tates that the g|  54 41 54 45 53 20 54 48 41 54 20 54 48 45 20 47
00007720  B0 BB DF A8 B6 B3 B3 DF BA B1 AB BA AD 72 AB B7  |od will enter.th|  4F 44 20 57 49 4C 4C 20 45 4E 54 45 52 8D 54 48
00007730  BA DF AF A6 AD BE B2 B6 BB DF AB B0 DF B5 B0 B6  |e pyramid to joi|  45 20 50 59 52 41 4D 49 44 20 54 4F 20 4A 4F 49
00007740  B1 DF AB B7 BA DF B0 AB B7 BA AD D1 DF 2B B7 BA  |n the other. The|  4E 20 54 48 45 20 4F 54 48 45 52 2E 20 D4 48 45
00007750  72 B0 AB B7 BA AD AC C0 72 72 2B B7 BA A6 DF B3  |.others?..They l|  8D 4F 54 48 45 52 53 3F 8D 8D D4 48 45 59 20 4C
00007760  BA BE A9 BA DF A6 B0 AA DF BE AB DF AB B7 BA DF  |eave you at the |  45 41 56 45 20 59 4F 55 20 41 54 20 54 48 45 20
00007770  AB B0 AF DF B0 B9 DF AB B7 BA DF AF A6 AD BE B2  |top of the pyram|  54 4F 50 20 4F 46 20 54 48 45 20 50 59 52 41 4D
00007780  B6 BB BE B1 BB DF A8 BE AB BC B7 DF B9 AD B0 B2  |idand watch from|  49 44 41 4E 44 20 57 41 54 43 48 20 46 52 4F 4D
00007790  DF BD BA B3 B0 A8 D1 FF 2B B7 BA DF BC A6 B3 B6  | below..The cyli|  20 42 45 4C 4F 57 2E 00 D4 48 45 20 43 59 4C 49
000077A0  B1 BB AD B6 BC BE B3 DF AD B0 BB DF B6 AC DF B2  |ndrical rod is m|  4E 44 52 49 43 41 4C 20 52 4F 44 20 49 53 20 4D
000077B0  BE BB BA DF B0 B9 DF BE 72 AC B2 B0 B0 AB B7 D3  |ade of a.smooth,|  41 44 45 20 4F 46 20 41 8D 53 4D 4F 4F 54 48 2C
000077C0  DF AC B7 B6 B1 A6 DF AA B1 B4 B1 B0 A8 B1 DF B2  | shiny unknown m|  20 53 48 49 4E 59 20 55 4E 4B 4E 4F 57 4E 20 4D
000077D0  BE AB BA AD B6 BE B3 D1 DF 36 AB DF B6 AC 72 BB  |aterial. It is.d|  41 54 45 52 49 41 4C 2E 20 C9 54 20 49 53 8D 44
000077E0  B6 B9 B9 B6 BC AA B3 AB DF AB B0 DF BD BA B3 B6  |ifficult to beli|  49 46 46 49 43 55 4C 54 20 54 4F 20 42 45 4C 49
000077F0  BA A9 BA DF AB B7 BE AB DF B6 AB DF BC B0 AA B3  |eve that it coul|  45 56 45 20 54 48 41 54 20 49 54 20 43 4F 55 4C
00007800  BB DF BD BA 72 B6 B1 DF AC AA BC B7 DF AF BA AD  |d be.in such per|  44 20 42 45 8D 49 4E 20 53 55 43 48 20 50 45 52
00007810  B9 BA BC AB DF BC B0 B1 BB B6 AB B6 B0 B1 DF BC  |fect condition c|  46 45 43 54 20 43 4F 4E 44 49 54 49 4F 4E 20 43
00007820  B0 B1 AC B6 BB BA AD B6 B1 B8 72 B7 B0 A8 DF B3  |onsidering.how l|  4F 4E 53 49 44 45 52 49 4E 47 8D 48 4F 57 20 4C
00007830  B0 B1 B8 DF B6 AB DF B2 BE A6 DF B7 BE A9 BA DF  |ong it may have |  4F 4E 47 20 49 54 20 4D 41 59 20 48 41 56 45 20
00007840  BD BA BA B1 DF B7 BA AD BA D1 DF 36 AB DF B6 AC  |been here. It is|  42 45 45 4E 20 48 45 52 45 2E 20 C9 54 20 49 53
00007850  72 BE BD B0 AA AB DF B0 B1 BA DF B2 BA AB BA AD  |.about one meter|  8D 41 42 4F 55 54 20 4F 4E 45 20 4D 45 54 45 52
00007860  DF B3 B0 B1 B8 DF BE B1 BB DF B9 B0 AA AD 72 BC  | long and four.c|  20 4C 4F 4E 47 20 41 4E 44 20 46 4F 55 52 8D 43
00007870  BA B1 AB B6 B2 BA AB BA AD AC DF B6 B1 DF BB B6  |entimeters in di|  45 4E 54 49 4D 45 54 45 52 53 20 49 4E 20 44 49
00007880  BE B2 BA AB BA AD D1 FF 2B B7 BA DF B7 B0 B3 BA  |ameter..The hole|  41 4D 45 54 45 52 2E 00 D4 48 45 20 48 4F 4C 45
00007890  DF B6 AC DF AD B0 AA B1 BB DF BE B1 BB DF BE BD  | is round and ab|  20 49 53 20 52 4F 55 4E 44 20 41 4E 44 20 41 42
000078A0  B0 AA AB DF B9 B0 AA AD 72 BC BA B1 AB B6 B2 BA  |out four.centime|  4F 55 54 20 46 4F 55 52 8D 43 45 4E 54 49 4D 45
000078B0  AB BA AD AC DF B6 B1 DF BB B6 BE B2 BA AB BA AD  |ters in diameter|  54 45 52 53 20 49 4E 20 44 49 41 4D 45 54 45 52
000078C0  DF BE B1 BB DF BE BD B0 AA AB DF B0 B1 BA 72 B2  | and about one.m|  20 41 4E 44 20 41 42 4F 55 54 20 4F 4E 45 8D 4D
000078D0  BA AB BA AD DF BE BD B0 A9 BA DF AB B7 BA DF B8  |eter above the g|  45 54 45 52 20 41 42 4F 56 45 20 54 48 45 20 47
000078E0  AD B0 AA B1 BB D1 DF 26 B0 AA DF BC B0 AA B3 BB  |round. You could|  52 4F 55 4E 44 2E 20 D9 4F 55 20 43 4F 55 4C 44
000078F0  72 BA BE AC B6 B3 A6 DF AD BA BE BC B7 DF B6 AB  |.easily reach it|  8D 45 41 53 49 4C 59 20 52 45 41 43 48 20 49 54
00007900  D1 FF 26 B0 AA DF A8 B0 AD B4 DF AA AF DF BE DF  |..You work up a |  2E 00 D9 4F 55 20 57 4F 52 4B 20 55 50 20 41 20
00007910  B3 B0 AB DF B0 B9 DF AC A8 BA BE AB DF BD AA AB  |lot of sweat but|  4C 4F 54 20 4F 46 20 53 57 45 41 54 20 42 55 54
00007920  DF B1 B0 AB B7 B6 B1 B8 72 B6 B1 AB BA AD BA AC  | nothing.interes|  20 4E 4F 54 48 49 4E 47 8D 49 4E 54 45 52 45 53
00007930  AB B6 B1 B8 DF B7 BE AF AF BA B1 AC D1 FF 26 B0  |ting happens..Yo|  54 49 4E 47 20 48 41 50 50 45 4E 53 2E 00 D9 4F
00007940  AA DF AF B6 BC B4 DF AA AF DF BE DF B3 B0 AB DF  |u pick up a lot |  55 20 50 49 43 4B 20 55 50 20 41 20 4C 4F 54 20
00007950  B0 B9 DF AC AF B3 B6 B1 AB BA AD AC DF BD AA AB  |of splinters but|  4F 46 20 53 50 4C 49 4E 54 45 52 53 20 42 55 54
00007960  72 B1 B0 AB B7 B6 B1 B8 DF BA B3 AC BA DF B7 BE  |.nothing else ha|  8D 4E 4F 54 48 49 4E 47 20 45 4C 53 45 20 48 41
00007970  AF AF BA B1 AC D1 FF 26 B0 AA DF BB B0 B1 D8 AB  |ppens..You don't|  50 50 45 4E 53 2E 00 D9 4F 55 20 44 4F 4E 27 54
00007980  DF B7 BE A9 BA DF B6 AB D1 FF 2B B7 BA DF B7 BE  | have it..The ha|  20 48 41 56 45 20 49 54 2E 00 D4 48 45 20 48 41
00007990  AC DF BD BA BA B1 DF AD B0 AA B8 B7 B3 A6 DF BC  |s been roughly c|  53 20 42 45 45 4E 20 52 4F 55 47 48 4C 59 20 43
000079A0  BE AD A9 BA BB DF B0 AA AB DF B0 B9 DF BB BE AD  |arved out of dar|  41 52 56 45 44 20 4F 55 54 20 4F 46 20 44 41 52
000079B0  B4 72 AC B3 BE AB BA D1 FF 2B B7 BA DF BD B0 B0  |k.slate..The boo|  4B 8D 53 4C 41 54 45 2E 00 D4 48 45 20 42 4F 4F
000079C0  AB AC DF BE AD BA DF B2 BE BB BA DF B0 B9 DF BE  |ts are made of a|  54 53 20 41 52 45 20 4D 41 44 45 20 4F 46 20 41
000079D0  DF AC B7 B6 B1 A6 DF B2 BE AB BA AD B6 BE B3 72  | shiny material.|  20 53 48 49 4E 59 20 4D 41 54 45 52 49 41 4C 8D
000079E0  A8 B7 B6 BC B7 DF BC B0 AA B3 BB DF B2 B0 B3 BB  |which could mold|  57 48 49 43 48 20 43 4F 55 4C 44 20 4D 4F 4C 44
000079F0  DF B6 AB AC BA B3 B9 DF AB B0 DF A6 B0 AA AD DF  | itself to your |  20 49 54 53 45 4C 46 20 54 4F 20 59 4F 55 52 20
00007A00  B9 BA BA AB D1 FF 2B B7 BA DF B7 BA B3 B2 BA AB  |feet..The helmet|  46 45 45 54 2E 00 D4 48 45 20 48 45 4C 4D 45 54
00007A10  DF A8 B0 AA B3 BB DF B9 B6 AB DF A9 BA AD A6 DF  | would fit very |  20 57 4F 55 4C 44 20 46 49 54 20 56 45 52 59 20
00007A20  B1 B6 BC BA B3 A6 DF B0 B1 DF A6 B0 AA AD B7 BA  |nicely on yourhe|  4E 49 43 45 4C 59 20 4F 4E 20 59 4F 55 52 48 45
00007A30  BE BB DF BE B1 BB DF B7 BE AC DF BE DF B9 BE BC  |ad and has a fac|  41 44 20 41 4E 44 20 48 41 53 20 41 20 46 41 43
00007A40  BA AF B3 BE AB BA DF AB B7 BE AB DF B6 AC 72 AC  |eplate that is.s|  45 50 4C 41 54 45 20 54 48 41 54 20 49 53 8D 53
00007A50  AF AD B6 B1 B4 B3 BA BB DF A8 B6 AB B7 DF B8 B0  |prinkled with go|  50 52 49 4E 4B 4C 45 44 20 57 49 54 48 20 47 4F
00007A60  B3 BB DF BB AA AC AB D1 FF 37 B0 A8 DF BB B0 DF  |ld dust..How do |  4C 44 20 44 55 53 54 2E 00 C8 4F 57 20 44 4F 20
00007A70  A6 B0 AA DF AF AD B0 AF B0 AC BA DF AB B0 DF B8  |you propose to g|  59 4F 55 20 50 52 4F 50 4F 53 45 20 54 4F 20 47
00007A80  BA AB DF AB B7 BA DF AC AA B6 AB DF B0 A9 BA AD  |et the suit over|  45 54 20 54 48 45 20 53 55 49 54 20 4F 56 45 52
00007A90  72 AB B7 B0 AC BA DF B7 AA B8 BA DF BD B0 B0 AB  |.those huge boot|  8D 54 48 4F 53 45 20 48 55 47 45 20 42 4F 4F 54
00007AA0  AC C0 FF 2B B7 BA DF B7 BA B3 B2 BA AB DF A8 B6  |s?.The helmet wi|  53 3F 00 D4 48 45 20 48 45 4C 4D 45 54 20 57 49
00007AB0  B3 B3 DF B1 B0 AB DF B9 B6 AB DF AB B7 AD B0 AA  |ll not fit throu|  4C 4C 20 4E 4F 54 20 46 49 54 20 54 48 52 4F 55
00007AC0  B8 B7 DF AB B7 BA 72 B0 AF BA B1 B6 B1 B8 DF B6  |gh the.opening i|  47 48 20 54 48 45 8D 4F 50 45 4E 49 4E 47 20 49
00007AD0  B1 DF AB B7 BA DF AC AA B6 AB D1 FF 26 B0 AA DF  |n the suit..You |  4E 20 54 48 45 20 53 55 49 54 2E 00 D9 4F 55 20
00007AE0  B9 BA BA B3 DF AC AB AD B0 B1 B8 BA AD DF BE B1  |feel stronger an|  46 45 45 4C 20 53 54 52 4F 4E 47 45 52 20 41 4E
00007AF0  BB DF AD BA B5 AA A9 BA B1 BE AB BA BB DF BE B9  |d rejuvenated af|  44 20 52 45 4A 55 56 45 4E 41 54 45 44 20 41 46
00007B00  AB BA AD 72 BA BE AB B6 B1 B8 DF AB B7 BA DF AF  |ter.eating the p|  54 45 52 8D 45 41 54 49 4E 47 20 54 48 45 20 50
00007B10  B3 BE B1 AB D1 FF 2B B7 B6 AC DF AF B3 BE B1 AB  |lant..This plant|  4C 41 4E 54 2E 00 D4 48 49 53 20 50 4C 41 4E 54
00007B20  DF B7 BE AC DF BE DF B7 AA B8 BA DF AF AA AD AF  | has a huge purp|  20 48 41 53 20 41 20 48 55 47 45 20 50 55 52 50
00007B30  B3 BA DF B9 B3 B0 A8 BA AD DF AB B7 BE AB B6 AC  |le flower thatis|  4C 45 20 46 4C 4F 57 45 52 20 54 48 41 54 49 53
00007B40  DF AC AB B6 B3 B3 DF A9 BA AD A6 DF BD AD B6 B8  | still very brig|  20 53 54 49 4C 4C 20 56 45 52 59 20 42 52 49 47
00007B50  B7 AB DF BE B1 BB DF BE DF BC B0 BE AD AC BA DF  |ht and a coarse |  48 54 20 41 4E 44 20 41 20 43 4F 41 52 53 45 20
00007B60  B8 AD BA BA B1 72 AC AB BA B2 D1 FF 2B B7 BA DF  |green.stem..The |  47 52 45 45 4E 8D 53 54 45 4D 2E 00 D4 48 45 20
00007B70  BE B3 B6 BA B1 DF AC BA BA B2 AC DF AB B0 DF BD  |alien seems to b|  41 4C 49 45 4E 20 53 45 45 4D 53 20 54 4F 20 42
00007B80  BA DF AC B1 B0 AD B6 B1 B8 D1 FF 39 B6 BB BB B3  |e snoring..Fiddl|  45 20 53 4E 4F 52 49 4E 47 2E 00 C6 49 44 44 4C
00007B90  B6 B1 B8 DF A8 B6 AB B7 DF AB B7 BA DF A8 BE B3  |ing with the wal|  49 4E 47 20 57 49 54 48 20 54 48 45 20 57 41 4C
00007BA0  B3 DF BB B0 BA AC DF B1 B0 AB 72 BE BC BC B0 B2  |l does not.accom|  4C 20 44 4F 45 53 20 4E 4F 54 8D 41 43 43 4F 4D
00007BB0  AF B3 B6 AC B7 DF BE B1 A6 AB B7 B6 B1 B8 D1 FF  |plish anything..|  50 4C 49 53 48 20 41 4E 59 54 48 49 4E 47 2E 00
00007BC0  2B B7 BA DF BC B0 AA AD AC BA DF AB B7 BE AB DF  |The course that |  D4 48 45 20 43 4F 55 52 53 45 20 54 48 41 54 20
00007BD0  A6 B0 AA DF AC BA AB DF B6 AC DF AB BE B4 B6 B1  |you set is takin|  59 4F 55 20 53 45 54 20 49 53 20 54 41 4B 49 4E
00007BE0  B8 DF A6 B0 AA 72 B6 B1 AB B0 DF AB B7 BA DF BC  |g you.into the c|  47 20 59 4F 55 8D 49 4E 54 4F 20 54 48 45 20 43
00007BF0  BA B1 AB BA AD DF B0 B9 DF AB B7 BA DF BA BE AD  |enter of the ear|  45 4E 54 45 52 20 4F 46 20 54 48 45 20 45 41 52
00007C00  AB B7 D1 DF 26 B0 AA DF BD B0 AB B7 72 BD BE B4  |th. You both.bak|  54 48 2E 20 D9 4F 55 20 42 4F 54 48 8D 42 41 4B
00007C10  BA DF B6 B1 DF AB B7 BA DF AF B3 BE B1 BA AB D8  |e in the planet'|  45 20 49 4E 20 54 48 45 20 50 4C 41 4E 45 54 27
00007C20  AC DF BC B0 AD BA D1 FF 2B B7 BA DF BC BE B3 BA  |s core..The cale|  53 20 43 4F 52 45 2E 00 D4 48 45 20 43 41 4C 45
00007C30  B1 BB BE AD DF B6 AC DF BE AB AB BE BC B7 BA BB  |ndar is attached|  4E 44 41 52 20 49 53 20 41 54 54 41 43 48 45 44
00007C40  DF AB B0 DF AB B7 BA DF BB B0 B0 AD D1 FF 39 B6  | to the door..Fi|  20 54 4F 20 54 48 45 20 44 4F 4F 52 2E 00 C6 49
00007C50  BB BB B3 B6 B1 B8 DF A8 B6 AB B7 DF AB B7 BA DF  |ddling with the |  44 44 4C 49 4E 47 20 57 49 54 48 20 54 48 45 20
00007C60  AD B0 BC B4 DF B9 BE BC BA DF BB B0 BA AC DF B1  |rock face does n|  52 4F 43 4B 20 46 41 43 45 20 44 4F 45 53 20 4E
00007C70  B0 AB 72 BE BC BC B0 B2 AF B3 B6 AC B7 DF BE B1  |ot.accomplish an|  4F 54 8D 41 43 43 4F 4D 50 4C 49 53 48 20 41 4E
00007C80  A6 AB B7 B6 B1 B8 D1 FF 26 B0 AA DF B9 B6 B1 BB  |ything..You find|  59 54 48 49 4E 47 2E 00 D9 4F 55 20 46 49 4E 44
00007C90  DF AB B7 BE AB DF AB B7 BA DF AC B7 B6 AF D8 AC  | that the ship's|  20 54 48 41 54 20 54 48 45 20 53 48 49 50 27 53
00007CA0  DF BC B0 AA AD AC BA DF B7 BE AC DF BD BA BA B1  | course has been|  20 43 4F 55 52 53 45 20 48 41 53 20 42 45 45 4E
00007CB0  AC BA AB DF AB B0 DF BE DF A9 BA AD A6 DF BB B6  |set to a very di|  53 45 54 20 54 4F 20 41 20 56 45 52 59 20 44 49
00007CC0  AC AB BE B1 AB DF AC AB BE AD DF AC A6 AC AB BA  |stant star syste|  53 54 41 4E 54 20 53 54 41 52 20 53 59 53 54 45
00007CD0  B2 DF BE B1 BB 72 A6 B0 AA DF B7 BE A9 BA DF AD  |m and.you have r|  4D 20 41 4E 44 8D 59 4F 55 20 48 41 56 45 20 52
00007CE0  AA B1 DF B0 AA AB DF B0 B9 DF AF B0 A8 BA AD D1  |un out of power.|  55 4E 20 4F 55 54 20 4F 46 20 50 4F 57 45 52 2E
00007CF0  DF DF 26 B0 AA DF BB AD B6 B9 AB 72 BE B6 B2 B3  |  You drift.aiml|  20 20 D9 4F 55 20 44 52 49 46 54 8D 41 49 4D 4C
00007D00  BA AC AC B3 A6 DF B6 B1 DF AC AF BE BC BA DF AA  |essly in space u|  45 53 53 4C 59 20 49 4E 20 53 50 41 43 45 20 55
00007D10  B1 AB B6 B3 DF A6 B0 AA DF BD B0 AB B7 DF BB B6  |ntil you both di|  4E 54 49 4C 20 59 4F 55 20 42 4F 54 48 20 44 49
00007D20  BA DF B6 B1 AB B7 BA DF BC B0 B3 BB D1 FF 2B B7  |e inthe cold..Th|  45 20 49 4E 54 48 45 20 43 4F 4C 44 2E 00 D4 48
00007D30  BA DF AF BE B1 BA B3 DF AC BA BA B2 AC DF AB B0  |e panel seems to|  45 20 50 41 4E 45 4C 20 53 45 45 4D 53 20 54 4F
00007D40  DF BD BA DF BB BE B2 BE B8 BA BB D1 FF 36 B9 DF  | be damaged..If |  20 42 45 20 44 41 4D 41 47 45 44 2E 00 C9 46 20
00007D50  A6 B0 AA DF AD BA BE B3 B3 A6 DF B9 BA BA B3 DF  |you really feel |  59 4F 55 20 52 45 41 4C 4C 59 20 46 45 45 4C 20
00007D60  AB B7 BE AB DF A8 BE A6 DE FF 2F B3 BA BE AC BA  |that way!.Please|  54 48 41 54 20 57 41 59 21 00 D0 4C 45 41 53 45
00007D70  D3 DF B2 A6 DF A9 B6 AD B8 B6 B1 DF BA BE AD AC  |, my virgin ears|  2C 20 4D 59 20 56 49 52 47 49 4E 20 45 41 52 53
00007D80  D1 FF 3E AD BA DF A6 B0 AA DF AB AD A6 B6 B1 B8  |..Are you trying|  2E 00 C1 52 45 20 59 4F 55 20 54 52 59 49 4E 47
00007D90  DF AB B0 DF AC A8 BA BE AD DF B0 AD DF BB B6 BB  | to swear or did|  20 54 4F 20 53 57 45 41 52 20 4F 52 20 44 49 44
00007DA0  DF A6 B0 AA DF B5 AA AC AB 72 B2 BE B4 BA DF BE  | you just.make a|  20 59 4F 55 20 4A 55 53 54 8D 4D 41 4B 45 20 41
00007DB0  DF B2 BA AC AC C0 FF 2B B7 BA AD BA DF B6 AC DF  | mess?.There is |  20 4D 45 53 53 3F 00 D4 48 45 52 45 20 49 53 20
00007DC0  B1 B0 DF A8 BE A6 DF B0 B9 DF B8 BA AB AB B6 B1  |no way of gettin|  4E 4F 20 57 41 59 20 4F 46 20 47 45 54 54 49 4E
00007DD0  B8 DF AB B7 BA DF AB B0 B0 B3 AC DF B0 AA AB B0  |g the tools outo|  47 20 54 48 45 20 54 4F 4F 4C 53 20 4F 55 54 4F
00007DE0  B9 DF AB B7 BA DF BD B0 A7 D1 FF 36 B1 DF AB B7  |f the box..In th|  46 20 54 48 45 20 42 4F 58 2E 00 C9 4E 20 54 48
00007DF0  BA DF BB B6 AC AB BE B1 BC BA D3 DF A6 B0 AA DF  |e distance, you |  45 20 44 49 53 54 41 4E 43 45 2C 20 59 4F 55 20
00007E00  B7 BA BE AD DF BE DF AC BC AD BE AF B6 B1 B8 72  |hear a scraping.|  48 45 41 52 20 41 20 53 43 52 41 50 49 4E 47 8D
00007E10  AC B0 AA B1 BB DF BE B1 BB DF BE DF B3 B0 AA BB  |sound and a loud|  53 4F 55 4E 44 20 41 4E 44 20 41 20 4C 4F 55 44
00007E20  DF BC B3 BE AF DE FF 36 AB DF B6 AC DF AC AB AA  | clap!.It is stu|  20 43 4C 41 50 21 00 C9 54 20 49 53 20 53 54 55
00007E30  BC B4 DF B6 B1 DF AB B7 BA DF B7 B0 B3 BA D1 DF  |ck in the hole. |  43 4B 20 49 4E 20 54 48 45 20 48 4F 4C 45 2E 20
00007E40  36 AB DF A8 B6 B3 B3 DF B1 B0 AB 72 BD AA BB B8  |It will not.budg|  C9 54 20 57 49 4C 4C 20 4E 4F 54 8D 42 55 44 47
00007E50  BA D1 FF B9 40 D2 40 2A 41 97 41 ED 41 12 42 7C  |e..f.-.U.H......|  45 2E 00 46 BF 2D BF D5 BE 68 BE 12 BE ED BD 83
00007E60  42 05 44 97 44 4A 46 B3 46 77 47 BB 47 A4 48 0C  |...H...l...d.[..|  BD FA BB 68 BB B5 B9 4C B9 88 B8 44 B8 5B B7 F3
00007E70  49 1D 49 37 49 49 49 64 49 88 49 B0 49 EB 49 49  |...H.....W.o....|  B6 E2 B6 C8 B6 B6 B6 9B B6 77 B6 4F B6 14 B6 B6
00007E80  4A D9 4B 36 4C 7A 4C AF 4C E9 4C 09 4D 33 4D 72  |.&.I...p.....L..|  B5 26 B4 C9 B3 85 B3 50 B3 16 B3 F6 B2 CC B2 8D
00007E90  4D C0 4D ED 4D E2 4E 46 4F 05 50 8B 50 D0 50 F4  |.?.........T./..|  B2 3F B2 12 B2 1D B1 B9 B0 FA AF 74 AF 2F AF 0B
00007EA0  50 5E 51 A6 51 0A 52 22 52 39 52 40 52 C2 52 ED  |...y...}.F...=..|  AF A1 AE 59 AE F5 AD DD AD C6 AD BF AD 3D AD 12
00007EB0  52 10 53 65 53 98 53 A9 53 C5 54 F9 54 B9 56 FB  |.....G.v.:...f..|  AD EF AC 9A AC 67 AC 56 AC 3A AB 06 AB 46 A9 04
00007EC0  56 1C 57 37 57 5A 57 7E 57 9D 57 C0 57 63 58 83  |...H.....B.?...||  A9 E3 A8 C8 A8 A5 A8 81 A8 62 A8 3F A8 9C A7 7C
00007ED0  58 9D 58 39 59 D8 59 AE 5A F7 5A 23 5B 77 5B D8  |.B.F.'.q...|...'|  A7 62 A7 C6 A6 27 A6 51 A5 08 A5 DC A4 88 A4 27
00007EE0  5B 40 5C 9F 5C BA 5C 97 5D FE 5E 0D 5F 63 5F C9  |...`.e.H.......6|  A4 BF A3 60 A3 45 A3 68 A2 01 A1 F2 A0 9C A0 36
00007EF0  5F 1E 60 48 60 95 60 5D 61 2E 62 EF 62 BC 63 D1  |.....J...Q...c..|  A0 E1 9F B7 9F 6A 9F A2 9E D1 9D 10 9D 43 9C 2E
00007F00  63 E7 63 FD 63 13 64 29 64 6C 64 BD 64 F2 64 53  |.......V...b....|  9C 18 9C 02 9C EC 9B D6 9B 93 9B 42 9B 0D 9B AC
00007F10  65 A9 65 DE 66 FD 66 1E 67 91 67 E2 67 33 68 93  |.v.!.....N...L.L|  9A 56 9A 21 99 02 99 E1 98 6E 98 1D 98 CC 97 6C
00007F20  68 B1 68 E3 68 48 69 77 69 FA 69 20 6A 75 6A 9B  |.n.............D|  97 4E 97 1C 97 B7 96 88 96 05 96 DF 95 8A 95 64
00007F30  6A F5 6A BB 6B E1 6B 0E 6C 3B 6C 66 6C 93 6C C0  |...d.....D...L.?|  95 0A 95 44 94 1E 94 F1 93 C4 93 99 93 6C 93 3F
00007F40  6C 0B 6D 9B 6D D6 6D 61 6E 91 6E 0A 6F 42 6F AC  |...D.)...N.....s|  93 F4 92 64 92 29 92 9E 91 6E 91 F5 90 BD 90 53
00007F50  6F DC 71 07 72 5C 72 B9 72 5F 73 DE 73 39 74 7B  |.#.....f...!.F..|  90 23 8E F8 8D A3 8D 46 8D A0 8C 21 8C C6 8B 84
00007F60  74 D5 74 11 75 98 77 88 78 02 79 3E 79 77 79 8A  |.*...G.W...A...U|  8B 2A 8B EE 8A 67 88 77 87 FD 86 C1 86 88 86 75
00007F70  79 B9 79 06 7A 69 7A A3 7A DC 7A 16 7B 6C 7B 8B  |.f.....\.#.....T|  86 46 86 F9 85 96 85 5C 85 23 85 E9 84 93 84 74
00007F80  7B C0 7B 28 7C 4E 7C 88 7C 2E 7D 4D 7D 6A 7D 82  |.?.W...W.Q.....}|  84 3F 84 D7 83 B1 83 77 83 D1 82 B2 82 95 82 7D
00007F90  7D B7 7D EB 7D 27 7E 3A A9 BA AD A6 AB B7 B6 B1  |.h...X.Everythin|  82 48 82 14 82 D8 81 C5 56 45 52 59 54 48 49 4E
00007FA0  B8 DF B6 AC DF BB BE AD B4 D1 DF DF 26 B0 AA DF  |g is dark.  You |  47 20 49 53 20 44 41 52 4B 2E 20 20 D9 4F 55 20
00007FB0  BC BE B1 D8 AB DF AC BA BA D1 FF 72 26 B0 AA DF  |can't see...You |  43 41 4E 27 54 20 53 45 45 2E 00 8D D9 4F 55 20
00007FC0  BC BE B1 DF BE B3 AC B0 DF AC BA BA C5 D2 FF FF  |can also see:-..|  43 41 4E 20 41 4C 53 4F 20 53 45 45 3A 2D 00 00
00007FD0  FF FF FF 2C B0 AD AD A6 D3 DF 36 DF BB B0 B1 D8  |...Sorry, I don'|  00 00 00 D3 4F 52 52 59 2C 20 C9 20 44 4F 4E 27
00007FE0  AB DF AA B1 BB BA AD AC AB BE B1 BB DF AB B7 BE  |t understand tha|  54 20 55 4E 44 45 52 53 54 41 4E 44 20 54 48 41
00007FF0  AB D1 DF 2B AD A6 DF AC B0 B2 BA BB B6 B9 B9 BA  |t. Try somediffe|  54 2E 20 D4 52 59 20 53 4F 4D 45 44 49 46 46 45
00008000  AD BA B1 AB DF A8 B0 AD BB AC D1 FF 26 B0 AA DF  |rent words..You |  52 45 4E 54 20 57 4F 52 44 53 2E 00 D9 4F 55 20
00008010  BC BE B1 D8 AB DF B8 B0 DF B6 B1 DF AB B7 BE AB  |can't go in that|  43 41 4E 27 54 20 47 4F 20 49 4E 20 54 48 41 54
00008020  DF BB B6 AD BA BC AB B6 B0 B1 D1 FF 26 B0 AA DF  | direction..You |  20 44 49 52 45 43 54 49 4F 4E 2E 00 D9 4F 55 20
00008030  BC BE B1 D8 AB D1 FF 26 B0 AA DF BE B3 AC B0 DF  |can't..You also |  43 41 4E 27 54 2E 00 D9 4F 55 20 41 4C 53 4F 20
00008040  B7 BE A9 BA C5 D2 FF D7 A8 B0 AD B1 D6 FF 31 B0  |have:-.(worn).No|  48 41 56 45 3A 2D 00 28 57 4F 52 4E 29 00 CE 4F
00008050  AB B7 B6 B1 B8 DF BE AB DF BE B3 B3 D1 FF 3B B0  |thing at all..Do|  54 48 49 4E 47 20 41 54 20 41 4C 4C 2E 00 C4 4F
00008060  DF A6 B0 AA DF AD BA BE B3 B3 A6 DF A8 BE B1 AB  | you really want|  20 59 4F 55 20 52 45 41 4C 4C 59 20 57 41 4E 54
00008070  DF AB B0 DF AE AA B6 AB DF B1 B0 A8 C0 FF 72 DF  | to quit now?.. |  20 54 4F 20 51 55 49 54 20 4E 4F 57 3F 00 8D 20
00008080  DF DF DF DF DF DF DF DF DF DF DF DF DF ED 3A 31  |             .EN|  20 20 20 20 20 20 20 20 20 20 20 20 20 12 C5 CE
00008090  3B 5F 30 39 5F 38 3E 32 3A 6D 72 72 3B B0 DF A6  |D.OF.GAME...Do y|  C4 A0 CF C6 A0 C7 C1 CD C5 92 8D 8D C4 4F 20 59
000080A0  B0 AA DF A8 BE B1 AB DF AB B0 DF AB AD A6 DF BE  |ou want to try a|  4F 55 20 57 41 4E 54 20 54 4F 20 54 52 59 20 41
000080B0  B8 BE B6 B1 C0 FF 3D A6 BA D1 DF DF 37 BE A9 BA  |gain?.Bye.  Have|  47 41 49 4E 3F 00 C2 59 45 2E 20 20 C8 41 56 45
000080C0  DF BE DF B1 B6 BC BA DF BB BE A6 D1 FF 3B B0 B1  | a nice day..Don|  20 41 20 4E 49 43 45 20 44 41 59 2E 00 C4 4F 4E
000080D0  BA D1 FF DF DF DF DF DF DF DF ED 2F AD BA AC AC  |e..       .Press|  45 2E 00 20 20 20 20 20 20 20 12 D0 52 45 53 53
000080E0  DF BE B1 A6 DF B4 BA A6 DF AB B0 DF BC B0 B1 AB  | any key to cont|  20 41 4E 59 20 4B 45 59 20 54 4F 20 43 4F 4E 54
000080F0  B6 B1 AA BA 6D FF 72 26 B0 AA DF B7 BE A9 BA DF  |inue...You have |  49 4E 55 45 92 00 8D D9 4F 55 20 48 41 56 45 20
00008100  AB BE B4 BA B1 DF FF DF AB AA AD B1 FF AC FF D1  |taken . turn.s..|  54 41 4B 45 4E 20 00 20 54 55 52 4E 00 53 00 2E
00008110  FF 26 B0 AA DF B7 BE A9 BA DF AC BC B0 AD BA BB  |.You have scored|  00 D9 4F 55 20 48 41 56 45 20 53 43 4F 52 45 44
00008120  DF FF D0 CD CA CF DF AF B0 B6 B1 AB AC D1 FF 26  | ./250 points..Y|  20 00 2F 32 35 30 20 50 4F 49 4E 54 53 2E 00 D9
00008130  B0 AA D8 AD BA DF B1 B0 AB DF A8 BA BE AD B6 B1  |ou're not wearin|  4F 55 27 52 45 20 4E 4F 54 20 57 45 41 52 49 4E
00008140  B8 DF B6 AB D1 FF 26 B0 AA DF BC BE B1 D8 AB D1  |g it..You can't.|  47 20 49 54 2E 00 D9 4F 55 20 43 41 4E 27 54 2E
00008150  DF DF 26 B0 AA AD DF B7 BE B1 BB AC DF BE AD BA  |  Your hands are|  20 20 D9 4F 55 52 20 48 41 4E 44 53 20 41 52 45
00008160  DF B9 AA B3 B3 D1 FF 26 B0 AA DF BE B3 AD BA BE  | full..You alrea|  20 46 55 4C 4C 2E 00 D9 4F 55 20 41 4C 52 45 41
00008170  BB A6 DF B7 BE A9 BA DF B6 AB D1 FF 36 AB D8 AC  |dy have it..It's|  44 59 20 48 41 56 45 20 49 54 2E 00 C9 54 27 53
00008180  DF B1 B0 AB DF B7 BA AD BA D1 FF 26 B0 AA DF BC  | not here..You c|  20 4E 4F 54 20 48 45 52 45 2E 00 D9 4F 55 20 43
00008190  BE B1 D8 AB DF BC BE AD AD A6 DF BE B1 A6 DF B2  |an't carry any m|  41 4E 27 54 20 43 41 52 52 59 20 41 4E 59 20 4D
000081A0  B0 AD BA D1 FF 26 B0 AA DF BB B0 B1 D8 AB DF B7  |ore..You don't h|  4F 52 45 2E 00 D9 4F 55 20 44 4F 4E 27 54 20 48
000081B0  BE A9 BA DF B6 AB D1 FF 26 B0 AA D8 AD BA DF BE  |ave it..You're a|  41 56 45 20 49 54 2E 00 D9 4F 55 27 52 45 20 41
000081C0  B3 AD BA BE BB A6 DF A8 BA BE AD B6 B1 B8 DF B6  |lready wearing i|  4C 52 45 41 44 59 20 57 45 41 52 49 4E 47 20 49
000081D0  AB D1 FF 26 FF 31 FF 36 B1 AC BA AD AB DF BB BE  |t..Y.N.Insert da|  54 2E 00 D9 00 CE 00 C9 4E 53 45 52 54 20 44 41
000081E0  AB BE DF BB B6 AC BC DF B0 AD DF AB BE AF BA D1  |ta disc or tape.|  54 41 20 44 49 53 43 20 4F 52 20 54 41 50 45 2E
000081F0  DF D7 3B 36 2C 3C DF B2 AA AC AB DF BD BA 72 B9  | (DISC must be.f|  20 28 C4 C9 D3 C3 20 4D 55 53 54 20 42 45 8D 46
00008200  B0 AD B2 BE AB AB BA BB D1 D6 DF ED 3B 6D B6 AC  |ormatted.) .D.is|  4F 52 4D 41 54 54 45 44 2E 29 20 12 C4 92 49 53
00008210  BC DF B0 AD DF ED 2B 6D BE AF BA C0 FF 2B A6 AF  |c or .T.ape?.Typ|  43 20 4F 52 20 12 D4 92 41 50 45 3F 00 D4 59 50
00008220  BA DF B6 B1 DF B9 B6 B3 BA B1 BE B2 BA D1 FF 2C  |e in filename..S|  45 20 49 4E 20 46 49 4C 45 4E 41 4D 45 2E 00 D3
00008230  AB BE AD AB DF AB B7 BA DF AB BE AF BA D1 FF 97  |tart the tape..H|  54 41 52 54 20 54 48 45 20 54 41 50 45 2E 00 68
00008240  7F BB 7F CF 7F D0 7F D1 7F D2 7F D3 7F 0C 80 2C  |.d.0./...-.,...S|  80 44 80 30 80 2F 80 2E 80 2D 80 2C 80 F3 7F D3
00008250  80 37 80 47 80 4E 80 5E 80 7E 80 B6 80 CD 80 D3  |.H.........i.2.,|  7F C8 7F B8 7F B1 7F A1 7F 81 7F 49 7F 32 7F 2C
00008260  80 F6 80 07 81 0D 81 0F 81 11 81 22 81 2F 81 46  |....~.~.~.~}~P~.|  7F 09 7F F8 7E F2 7E F0 7E EE 7E DD 7E D0 7E B9
00008270  81 67 81 7C 81 8B 81 A5 81 B8 81 D3 81 D5 81 D7  |~.~.~T~z~g~,~*~(|  7E 98 7E 83 7E 74 7E 5A 7E 47 7E 2C 7E 2A 7E 28
00008280  81 1D 82 2F 82 FF FF FF 02 02 09 02 FF 06 1E 05  |~.}P}...........|  7E E2 7D D0 7D 00 00 00 FD FD F6 FD 00 F9 E1 FA
00008290  09 FF 02 08 05 06 FF 08 05 09 07 FF 0A 06 FF 01  |................|  F6 00 FD F7 FA F9 00 F7 FA F6 F8 00 F5 F9 00 FE
000082A0  05 FF 04 04 02 25 03 0A FF 01 09 FF 09 0C 05 17  |.....Z..........|  FA 00 FB FB FD DA FC F5 00 FE F6 00 F6 F3 FA E8
000082B0  01 0D FF 04 0B 02 13 01 14 FF 03 0B 02 10 0A 0F  |................|  FE F2 00 FB F4 FD EC FE EB 00 FC F4 FD EF F5 F0
000082C0  04 0E FF 02 0D 0A 0F FF 03 0D 0A 0E 01 17 FF 02  |................|  FB F1 00 FD F2 F5 F0 00 FC F2 F5 F1 FE E8 00 FD
000082D0  11 03 12 04 0D FF 0A 10 09 14 01 16 02 15 FF 0A  |................|  EE FC ED FB F2 00 F5 EF F6 EB FE E9 FD EA 00 F5
000082E0  1A 04 15 09 19 03 18 02 10 01 14 FF 04 0C 02 16  |................|  E5 FB EA F6 E6 FC E7 FD EF FE EB 00 FB F3 FD E9
000082F0  03 14 FF 04 12 0A 11 01 13 03 0C FF 01 16 03 11  |................|  FC EB 00 FB ED F5 EE FE EC FC F3 00 FE E9 FC EE
00008300  09 12 02 19 FF 04 15 01 11 02 13 FF 06 0B 07 0F  |................|  F6 ED FD E6 00 FB EA FE EE FD EC 00 F9 F4 F8 F0
00008310  08 18 FF 07 17 06 12 05 19 FF 08 15 05 12 06 18  |................|  F7 E7 00 F8 E8 F9 ED FA E6 00 F7 EA FA ED F9 E7
00008320  FF 09 12 06 1F FF 02 1C FF 05 1B FF 01 24 FF 02  |.............{..|  00 F6 ED F9 E0 00 FD E3 00 FA E4 00 FE DB 00 FD
00008330  04 06 24 FF 05 21 07 1A FF 08 22 01 23 FF 08 1F  |..{..~....}.|...|  FB F9 DB 00 FA DE F8 E5 00 F7 DD FE DC 00 F7 E0
00008340  FF 05 20 FF 02 20 FF 02 1D 07 1E FF 06 09 FF 05  |................|  00 FA DF 00 FD DF 00 FD E2 F8 E1 00 F9 F6 00 FA
00008350  28 FF FF 08 26 FF 85 82 86 82 87 82 88 82 8D 82  |W...Y.Z}Y}X}W}R}|  D7 00 00 F7 D9 00 7A 7D 79 7D 78 7D 77 7D 72 7D
00008360  92 82 97 82 9C 82 9F 82 A2 82 A9 82 AC 82 B3 82  |M}H}C}`}]}v}s}l}|  6D 7D 68 7D 63 7D 60 7D 5D 7D 56 7D 53 7D 4C 7D
00008370  BA 82 C3 82 C8 82 CF 82 D6 82 DF 82 EC 82 F3 82  |e}<}7}0})} }.}.}|  45 7D 3C 7D 37 7D 30 7D 29 7D 20 7D 13 7D 0C 7D
00008380  FC 82 05 83 0C 83 13 83 1A 83 21 83 26 83 29 83  |.}.|.|.|.|~|Y|V||  03 7D FA 7C F3 7C EC 7C E5 7C DE 7C D9 7C D6 7C
00008390  2C 83 2F 83 34 83 39 83 3E 83 41 83 44 83 47 83  |S|P|K|F|A|.|.|.||  D3 7C D0 7C CB 7C C6 7C C1 7C BE 7C BB 7C B8 7C
000083A0  4C 83 4F 83 52 83 53 83 31 DF DF DF 01 31 30 2D  |.|.|.|.|N   .NOR|  B3 7C B0 7C AD 7C AC 7C CE 20 20 20 FE CE CF D2
000083B0  2B 01 2C DF DF DF 02 2C 30 2A 2B 02 3A DF DF DF  |T.S   .SOUT.E   |  D4 FE D3 20 20 20 FD D3 CF D5 D4 FD C5 20 20 20
000083C0  03 3A 3E 2C 2B 03 28 DF DF DF 04 28 3A 2C 2B 04  |.EAST.W   .WEST.|  FC C5 C1 D3 D4 FC D7 20 20 20 FB D7 C5 D3 D4 FB
000083D0  31 3A DF DF 05 31 28 DF DF 06 2C 3A DF DF 07 2C  |NE  .NW  .SE  .S|  CE C5 20 20 FA CE D7 20 20 F9 D3 C5 20 20 F8 D3
000083E0  28 DF DF 08 2A DF DF DF 09 2A 2F DF DF 09 3C 33  |W  .U   .UP  .CL|  D7 20 20 F7 D5 20 20 20 F6 D5 D0 20 20 F6 C3 CC
000083F0  36 32 09 3E 2C 3C 3A 09 3B DF DF DF 0A 3B 30 28  |IM.ASCE.D   .DOW|  C9 CD F6 C1 D3 C3 C5 F6 C4 20 20 20 F5 C4 CF D7
00008400  31 0A 3B 3A 2C 3C 0A 37 3A 3E 3B 14 3E 33 2B 3E  |N.DESC.HEAD.ALTA|  CE F5 C4 C5 D3 C3 F5 C8 C5 C1 C4 EB C1 CC D4 C1
00008410  15 31 30 2C 3A 16 3A 32 3A 2D 16 39 33 3E 2C 17  |.NOSE.EMER.FLAS.|  EA CE CF D3 C5 E9 C5 CD C5 D2 E9 C6 CC C1 D3 E8
00008420  3A 26 3A DF 18 2D 2A 3D 26 18 2D 2A 3D 36 18 3A  |EYE .RUBY.RUBI.E|  C5 D9 C5 20 E7 D2 D5 C2 D9 E7 D2 D5 C2 C9 E7 C5
00008430  26 3A 2C 18 2C 2B 36 3C 19 37 3E 31 3B 19 2D 30  |YES.STIC.HAND.RO|  D9 C5 D3 E7 D3 D4 C9 C3 E6 C8 C1 CE C4 E6 D2 CF
00008440  3B DF 1A 2B 36 2F DF 1B 2C 2F 3A 3E 1B 3C 3E 33  |D .TIP .SPEA.CAL|  C4 20 E5 D4 C9 D0 20 E4 D3 D0 C5 C1 E4 C3 C1 CC
00008450  3A 1C 3B 30 30 2D 1D 3D 30 30 2B 1E 2C 2A 36 2B  |E.DOOR.BOOT.SUIT|  C5 E3 C4 CF CF D2 E2 C2 CF CF D4 E1 D3 D5 C9 D4
00008460  1F 2C 2F 3E 3C 1F 3D 2A 2B 2B 20 2D 3A 3C 3A 21  |.SPAC.BUTT.RECE~|  E0 D3 D0 C1 C3 E0 C2 D5 D4 D4 DF D2 C5 C3 C5 DE
00008470  3D 3A 3E 3B 22 3C 30 31 3B 23 29 3A 37 36 24 2F  |BEAD}COND|VEHI{P|  C2 C5 C1 C4 DD C3 CF CE C4 DC D6 C5 C8 C9 DB D0
00008480  2D 3A 2F 25 30 3D 2C 3A 26 37 30 33 3A 27 3D 2D  |REPZOBSEYHOLEXBR|  D2 C5 D0 DA CF C2 D3 C5 D9 C8 CF CC C5 D8 C2 D2
00008490  36 3C 28 3D 30 27 DF 29 2C 36 38 31 2A 2D 30 3C  |ICWBOX VSIGNUROC|  C9 C3 D7 C2 CF D8 20 D6 D3 C9 C7 CE D5 D2 CF C3
000084A0  34 2B 28 3E 33 33 2C 33 3E 3D 3A 2D 2C 37 36 2F  |KTWALLSLABERSHIP|  CB D4 D7 C1 CC CC D3 CC C1 C2 C5 D2 D3 C8 C9 D0
000084B0  2E 2C 37 3E 3B 2F 2C 34 3A 33 30 37 3A 33 32 31  |QSHADPSKELOHELMN|  D1 D3 C8 C1 C4 D0 D3 CB C5 CC CF C8 C5 CC CD CE
000084C0  32 3E 3C 37 32 2F 3E 31 3A 33 3C 30 31 2B 33 3C  |MACHMPANELCONTLC|  CD C1 C3 C8 CD D0 C1 CE C5 CC C3 CF CE D4 CC C3
000084D0  30 31 2C 33 3D 3E 2D DF 34 36 31 2C 3C 34 2B 30  |ONSLBAR KINSCKTO|  CF CE D3 CC C2 C1 D2 20 CB C9 CE D3 C3 CB D4 CF
000084E0  30 33 35 3C 2A 3D 3A 36 34 3A 26 DF 37 CE DF DF  |OLJCUBEIKEY H1  |  CF CC CA C3 D5 C2 C5 C9 CB C5 D9 20 C8 31 20 20
000084F0  DF 38 CD DF DF DF 39 CC DF DF DF 3A CB DF DF DF  | G2   F3   E4   |  20 C7 32 20 20 20 C6 33 20 20 20 C5 34 20 20 20
00008500  3B 2C 3C 2D 3A 3C 3E 33 36 3A 3E 2C 3A 3E 2B 3F  |DSCRECALIEASEAT`|  C4 D3 C3 D2 C5 C3 C1 CC C9 C5 C1 D3 C5 C1 D4 C0
00008510  2C 2B 30 31 40 33 3E 2B 36 41 3E 32 3E 2D 42 2F  |STON.LATI.AMAR.P|  D3 D4 CF CE BF CC C1 D4 C9 BE C1 CD C1 D2 BD D0
00008520  33 3E 31 42 3A 2A 2D 30 43 2C 2B 3E 2B 44 3E 39  |LAN.EURO.STAT.AF|  CC C1 CE BD C5 D5 D2 CF BC D3 D4 C1 D4 BB C1 C6
00008530  2D 36 45 3C 3E 31 3E 46 38 3A 2B DF 64 2B 3E 34  |RI.CANA.GET .TAK|  D2 C9 BA C3 C1 CE C1 B9 C7 C5 D4 20 9B D4 C1 CB
00008540  3A 64 3C 3E 2D 2D 64 3B 2D 30 2F 65 2D 3A 32 30  |E.CARR.DROP.REMO|  C5 9B C3 C1 D2 D2 9B C4 D2 CF D0 9A D2 C5 CD CF
00008550  66 28 3A 3E 2D 67 36 DF DF DF 68 36 31 29 3A 68  |.WEAR.I   .INVE.|  99 D7 C5 C1 D2 98 C9 20 20 20 97 C9 CE D6 C5 97
00008560  33 DF DF DF 69 33 30 30 34 69 2E 2A 36 2B 6A 2C  |L   .LOOK.QUIT.S|  CC 20 20 20 96 CC CF CF CB 96 D1 D5 C9 D4 95 D3
00008570  2B 30 2F 6A 2C 3E 29 3A 6B 33 30 3E 3B 6C 2F 2A  |TOP.SAVE.LOAD.PU|  D4 CF D0 95 D3 C1 D6 C5 94 CC CF C1 C4 93 D0 D5
00008580  2C 37 6D 2B 30 2A 3C 6E 3A 27 3E 32 6F 30 31 DF  |SH.TOUC.EXAM.ON |  D3 C8 92 D4 CF D5 C3 91 C5 D8 C1 CD 90 CF CE 20
00008590  DF 70 30 39 39 DF 71 36 31 2C 3A 72 2C 3C 30 2D  | .OFF .INSE.SCOR|  20 8F CF C6 C6 20 8E C9 CE D3 C5 8D D3 C3 CF D2
000085A0  73 2F 2A 33 33 74 36 31 DF DF 75 32 3E 25 3A 76  |.PULL.IN  .MAZE.|  8C D0 D5 CC CC 8B C9 CE 20 20 8A CD C1 DA C5 89
000085B0  2D 3A 3E 3B 77 30 2F 3A 31 78 3C 33 30 2C 79 33  |READ.OPEN.CLOS.L|  D2 C5 C1 C4 88 CF D0 C5 CE 87 C3 CC CF D3 86 CC
000085C0  3E 26 DF 7A 2F 2A 2B DF 7A 30 2A 2B DF 7B 32 30  |AY .PUT .OUT .MO|  C1 D9 20 85 D0 D5 D4 20 85 CF D5 D4 20 84 CD CF
000085D0  29 3A 7C 33 36 39 2B 7D 28 3E 36 2B 7E 2C 28 3E  |VE.LIFT.WAIT.SWA|  D6 C5 83 CC C9 C6 D4 82 D7 C1 C9 D4 81 D3 D7 C1
000085E0  2F 7F 2B 2D 3E 3B 7F 3A 27 3C 37 7F 39 30 2D DF  |P.TRAD.EXCH.FOR |  D0 80 D4 D2 C1 C4 80 C5 D8 C3 C8 80 C6 CF D2 20
000085F0  80 28 36 2B 37 80 3B 36 3E 33 81 34 36 33 33 82  |.WITH.DIAL~KILL}|  7F D7 C9 D4 C8 7F C4 C9 C1 CC 7E CB C9 CC CC 7D
00008600  33 36 2C 2B 83 2F 2D 3E 26 84 3A 31 2B 3A 85 33  |LIST|PRAY{ENTEZL|  CC C9 D3 D4 7C D0 D2 C1 D9 7B C5 CE D4 C5 7A CC
00008610  3A 3E 29 86 2C 36 2B DF 87 28 3E 29 3A 88 2D 2A  |EAVYSIT XWAVEWRU|  C5 C1 D6 79 D3 C9 D4 20 78 D7 C1 D6 C5 77 D2 D5
00008620  3D DF 89 3A 3E 2B DF 8A 39 2A 3C 34 8B 2C 37 36  |B VEAT UFUCKTSHI|  C2 20 76 C5 C1 D4 20 75 C6 D5 C3 CB 74 D3 C8 C9
00008630  2B 8C 3B 3E 32 31 8D 3A 32 2F 2B 8E D5 DF DF DF  |TSDAMNREMPTQ*   |  D4 73 C4 C1 CD CE 72 C5 CD D0 D4 71 2A 20 20 20
00008640  FF 00 00 00 00 00 FC 01 01 01 FE 01 02 FC 02 04  |................|  00 FF FF FF FF FF 03 FE FE FE 01 FE FD 03 FD FB
00008650  FC 02 0B 02 FC FC 04 1F 04 FC FC FC 06 FC FC 07  |................|  03 FD F4 FD 03 03 FB E0 FB 03 03 03 F9 03 03 F8
00008660  07 FC FC 0A 1A FC 28 FC 1E FC FC FC FC FC 1F FF  |......W.........|  F8 03 03 F5 E5 03 D7 03 E1 03 03 03 03 03 E0 00
'''