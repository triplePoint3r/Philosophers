NAME        = philo

CC          = cc
CFLAGS      = -Wall -Wextra -Werror -pthread

HEADER      = header.h

SRCS        = main.c \
              validate_arg.c \
              utils.c \
              routine.c \
              monitor.c \
              init_philo.c \
              helpers.c

OBJS        = $(SRCS:.c=.o)

all: $(NAME)

$(NAME): $(OBJS)
	$(CC) $(CFLAGS) $(OBJS) -o $(NAME)

clean:
	rm -f $(OBJS)

fclean: clean
	rm -f $(NAME)

re: fclean all

.PHONY: all clean fclean re
