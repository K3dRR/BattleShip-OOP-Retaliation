import pygame
import sys
from core.game_controller import GameController
from ui import GameInterface
from menu import MainMenu
from systems.music_manager import MusicManager
from systems.asset_manager import AssetManager
from settings import WINDOW_WIDTH, WINDOW_HEIGHT, DEFAULT_CELL_SIZE
from enums import GameState

if __name__ == "__main__":
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Морской Бой: Возмездие ООП")

    music_manager = MusicManager()
    asset_manager = AssetManager(DEFAULT_CELL_SIZE)
    asset_manager.load_core_assets()
    asset_manager.load_menu_assets()

    menu = MainMenu(screen, music_manager, asset_manager)
    is_server, target_ip, custom_settings = menu.run()

    controller = GameController(
        is_server=is_server,
        ip_address=target_ip,
        music_manager=music_manager,
        custom_settings=custom_settings
    )

    interface = GameInterface(screen, asset_manager)
    clock = pygame.time.Clock()
    running = True
    last_state = GameState.LOBBY.value

    while running:
        while not controller.network.packet_queue.empty():
            packet = controller.network.packet_queue.get()
            controller.parser.parse_packet(packet)

        music_manager.switch_state(controller.state)

        if last_state == GameState.LOBBY.value and controller.state == GameState.PLACEMENT.value:
            b_size = controller.settings.board_size
            dynamic_cell_size = min(45, 420 // b_size)
            asset_manager.cell_size = dynamic_cell_size
            asset_manager.load_core_assets()
            interface.update_dimensions(b_size, dynamic_cell_size)
            last_state = GameState.PLACEMENT.value

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            music_manager.process_event(event)

            if event.type == pygame.KEYDOWN:
                if controller.chat_active:
                    controller.process_chat_typing(event)
                else:
                    if event.key == pygame.K_F11:
                        pygame.display.toggle_fullscreen()
                    if event.key == pygame.K_r and controller.state == GameState.PLACEMENT.value:
                        controller.placement_horizontal = not controller.placement_horizontal
                    if event.key == pygame.K_ESCAPE:
                        controller.cancel_active_ability()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mouse_pos = pygame.mouse.get_pos()

                ability = interface.get_ability_click(mouse_pos)
                if ability:
                    controller.process_shop_click(ability)
                    continue

                enemy_cell = interface.get_cell_from_click(mouse_pos, *interface.enemy_board_offset,
                                                           controller.settings.board_size)
                if enemy_cell:
                    controller.process_enemy_board_click(*enemy_cell)
                    continue

                my_cell = interface.get_cell_from_click(mouse_pos, *interface.my_board_offset,
                                                        controller.settings.board_size)
                if my_cell:
                    if controller.state == GameState.PLACEMENT.value:
                        controller.process_placement_click(*my_cell)
                    elif controller.state == GameState.PLAYING.value:
                        controller.process_my_board_click(*my_cell)
                    continue


                sticker_to_send = interface.handle_chat_click(mouse_pos)
                if sticker_to_send:
                    controller.send_chat_message(text="", sticker=sticker_to_send)
                    continue

                if interface.chat_input_rect.collidepoint(mouse_pos):
                    controller.chat_active = True
                else:
                    controller.chat_active = False

        controller.update()
        interface.render(controller)
        clock.tick(60)

    pygame.quit()
    sys.exit()