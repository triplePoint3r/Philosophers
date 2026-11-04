/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   header.h                                           :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: zshkukan <zshkukan@student.42amman.com>    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/06/15 08:55:32 by zshkukan          #+#    #+#             */
/*   Updated: 2026/06/16 18:12:31 by zshkukan         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#ifndef HEADER_H
# define HEADER_H

# include <unistd.h>
# include <pthread.h>
# include <stdio.h>
# include <stdlib.h>
# include <string.h>
# include <sys/time.h>

typedef struct s_philo	t_philo;

typedef struct s_table
{
	int				n_philosophers;
	long			time_to_die;
	long			time_to_eat;
	long			time_to_sleep;
	int				num_of_meals;
	long			start_time;
	int				simulation_end;	
	pthread_mutex_t	*forks;
	pthread_mutex_t	print_lock;
	pthread_mutex_t	end_lock;
	t_philo			*philo;
}	t_table;

typedef struct s_philo
{
	int				id;
	pthread_t		thread_philo;
	pthread_mutex_t	*left_fork;
	pthread_mutex_t	*right_fork;
	pthread_mutex_t	meal_lock;
	long			last_time_eat;
	int				meals;
	t_table			*table;
}	t_philo;

int		isdigit_p(char s);
long	atol_p(char *num);
int		check_overflow(char *num);
long	get_time_ms(void);
void	ft_usleep(t_philo *philo, long long ms);
int		get_simulation_end(t_table *t);
void	set_simulation_end(t_table *t);
void	print_status(t_philo *p, char *status);
void	print_death(t_philo *p);
int		validate_input(int argc, char **argv);
t_table	*init_program(int argc, char **args);
void	clean_table(t_table *t);
void	*routine(void *t);
int		monitor(t_table *t);
int		start_sim(t_table *t);

#endif
